import assert from "node:assert/strict";
import hre from "hardhat";

// Integration regressions exercise both the holder and approved-operator paths.
describe("Security regressions", function () {
  let ethers: any, token: any, owner: any, alice: any, bob: any, operator: any;
  let general: string, locked: string;

  beforeEach(async function () {
    ({ ethers } = await hre.network.getOrCreate());
    [owner, alice, bob, operator] = await ethers.getSigners();
    token = await ethers.deployContract("ERC1400Style");
    await token.waitForDeployment();
    general = await token.GENERAL();
    locked = await token.LOCKED();
  });

  async function send(tx: any) { await (await tx).wait(); }
  async function balances(account: any, total: bigint, g: bigint, l: bigint) {
    assert.equal(await token.balanceOf(account.address), total);
    assert.equal(await token.balanceOfPartition(general, account.address), g);
    assert.equal(await token.balanceOfPartition(locked, account.address), l);
    assert.equal(total, g + l);
  }

  it("transferFrom cannot spend LOCKED tokens; failed transfer preserves allowance", async function () {
    await send(token.mintToPartition(alice.address, 5n, locked));
    await send(token.connect(alice).approve(operator.address, 5n));
    await assert.rejects(token.connect(operator).transferFrom(alice.address, bob.address, 5n), /Insufficient GENERAL partition balance/);
    await balances(alice, 5n, 0n, 5n);
    await balances(bob, 0n, 0n, 0n);
    assert.equal(await token.allowance(alice.address, operator.address), 5n);
  });

  it("transferFrom updates the token owner's partitions, not the operator's", async function () {
    await send(token.mintToPartition(alice.address, 100n, general));
    await send(token.mintToPartition(alice.address, 5n, locked));
    await send(token.connect(alice).approve(operator.address, 10n));
    await send(token.connect(operator).transferFrom(alice.address, bob.address, 10n));
    await balances(alice, 95n, 90n, 5n);
    await balances(bob, 10n, 10n, 0n);
    await balances(operator, 0n, 0n, 0n);
    assert.equal(await token.totalSupply(), 105n);
    assert.equal(await token.allowance(alice.address, operator.address), 0n);
  });

  it("mixed transfers, return transfers and self-transfers preserve partition totals", async function () {
    await send(token.mintToPartition(alice.address, 100n, general));
    await send(token.mintToPartition(alice.address, 20n, locked));
    await send(token.connect(alice).transfer(bob.address, 30n));
    await send(token.connect(bob).approve(operator.address, 10n));
    await send(token.connect(operator).transferFrom(bob.address, alice.address, 10n));
    await send(token.connect(alice).transfer(alice.address, 5n));
    await balances(alice, 100n, 80n, 20n);
    await balances(bob, 20n, 20n, 0n);
    assert.equal(await token.totalSupply(), 120n);
  });

  it("cannot move mixed holdings beyond GENERAL balance via either path", async function () {
    await send(token.mintToPartition(alice.address, 5n, general));
    await send(token.mintToPartition(alice.address, 10n, locked));
    await send(token.connect(alice).approve(operator.address, 15n));
    await assert.rejects(token.connect(alice).transfer(bob.address, 6n), /Insufficient GENERAL partition balance/);
    await assert.rejects(token.connect(operator).transferFrom(alice.address, bob.address, 6n), /Insufficient GENERAL partition balance/);
    await balances(alice, 15n, 5n, 10n);
  });

  it("invalid recipient rolls back partition accounting", async function () {
    await send(token.mintToPartition(alice.address, 10n, general));
    await assert.rejects(token.connect(alice).transfer(ethers.ZeroAddress, 1n));
    await balances(alice, 10n, 10n, 0n);
    assert.equal(await token.balanceOfPartition(general, ethers.ZeroAddress), 0n);
  });

  it("invalid partition and unauthorized mint cannot change supply", async function () {
    await assert.rejects(token.mintToPartition(alice.address, 10n, ethers.id("BAD")), /Invalid partition/);
    await assert.rejects(token.connect(alice).mintToPartition(alice.address, 10n, general));
    assert.equal(await token.totalSupply(), 0n);
    await balances(alice, 0n, 0n, 0n);
  });

  for (const rule of ["recipient", "revoked", "lockup"]) {
    it(`ERC3643 transferFrom enforces ${rule} restrictions`, async function () {
      const t = await ethers.deployContract("ERC3643Style");
      await t.waitForDeployment();
      await send(t.setInvestorStatus(alice.address, true, false));
      await send(t.setInvestorStatus(bob.address, true, false));
      await send(t.mint(alice.address, 100n));
      await send(t.connect(alice).approve(operator.address, 10n));
      let reason: RegExp;
      if (rule === "recipient") {
        await send(t.setInvestorStatus(bob.address, false, false));
        reason = /Recipient not approved or revoked/;
      } else if (rule === "revoked") {
        await send(t.setInvestorStatus(alice.address, true, true));
        reason = /Sender revoked/;
      } else {
        const block = await ethers.provider.getBlock("latest");
        await send(t.setLockup(alice.address, block.timestamp + 86400));
        reason = /Sender in lockup/;
      }
      await assert.rejects(t.connect(operator).transferFrom(alice.address, bob.address, 10n), reason);
      assert.equal(await t.balanceOf(alice.address), 100n);
      assert.equal(await t.balanceOf(bob.address), 0n);
      assert.equal(await t.allowance(alice.address, operator.address), 10n);
    });
  }

  it("ERC3643 administrative functions require the owner", async function () {
    const t = await ethers.deployContract("ERC3643Style");
    await t.waitForDeployment();
    await assert.rejects(t.connect(alice).setInvestorStatus(alice.address, true, false));
    await assert.rejects(t.connect(alice).setLockup(bob.address, 0n));
    await assert.rejects(t.connect(alice).mint(alice.address, 100n));
    assert.equal(await t.approved(alice.address), false);
    assert.equal(await t.totalSupply(), 0n);
  });
});
