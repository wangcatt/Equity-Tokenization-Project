# Sample Hardhat 3 Project (`mocha` and `ethers`)

# Equity Tokenization Project - Smart Contract Architecture

This repository contains the smart contract implementations and automated testing for the "Compliance-Aware Equity Token Architectures" project (Member A's deliverables).

## Project Overview
This project compares three simplified Ethereum token architectures to quantify the Gas cost and efficiency trade-offs of compliance controls:
1. `ERC20Baseline.sol`: Unrestricted baseline.
2. `ERC1400Style.sol`: Partition-based transfer restrictions.
3. `ERC3643Style.sol`: Identity allowlist and lock-up restrictions (with configurable KYC parameters based on industry feedback).

## Environment Setup
Ensure you have Node.js installed.
npm install
npm install @openzeppelin/contracts

*(Note for Windows PowerShell users: Use `npm.cmd` instead of `npm`)*

## Compilation and Testing
- Compile contracts:
  npx hardhat compile

- Run automated tests:
  npx hardhat test

*(This will execute 5 tests, verifying baseline transfers, partition limits, allowlist rejections, dynamic KYC toggles, and lock-up expiration flows.)*

## Gas Measurement
To run the Gas measurement script and output the baseline data:
npx hardhat run scripts/measure_gas.ts

The results will be saved to `results/gas_raw.csv`.
