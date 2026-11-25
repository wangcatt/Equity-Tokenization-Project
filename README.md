# Compliance-Aware Equity Token Architecture Simulation

## Project Overview
This repository contains the complete simulation framework for comparing three equity tokenization architectures (ERC-20, ERC-1400, ERC-3643, and a Hybrid model). It bridges micro-level smart contract testing with macro-level Monte Carlo market simulations.

## Team Members
*   **[Wang Zicheng]**: Smart Contract Development & Gas Measurement
*   **[Li Jieru]**: Automated Testing & Micro-level Data Analysis
*   **[Sun Jiahui]**: Agent-based Modeling, Macro Simulation & Interactive Sandbox

## Key Features
1.  **Micro-level Verification**: 53 real test cases executed in Hardhat, proving 100% policy enforcement rate for compliance rules.
2.  **Macro-level Simulation**: Agent-based Monte Carlo simulation quantifying Gas friction and liquidity discounts.
3.  **Interactive Sandbox**: A Streamlit dashboard allowing users to adjust parameters (Whitelist, Lockup, Pre-check) and compare issuer profiles (Retail vs Institutional).
4.  **Decision Matrix**: Addressing the trade-off between compliance safety and market liquidity.

## How to Run the Sandbox

1. Clone this repository:
   ```bash
   git clone [your-repo-link]
   cd Equity-Tokenization-Project
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Generate the latest simulation data (optional, pre-calculated CSVs are provided):
   ```bash
   cd simulation
   python monte_carlo.py
   cd ..  
   ```
4. Launch the interactive Streamlit Sandbox:
   ```bash
   streamlit run dashboard/app.py
   ```
## Results Highlight
*   Smart contracts can perfectly intercept non-compliant transfers (100% rate).
*   Strict compliance (ERC-3643) causes ~50% liquidity loss in macro simulations.
*   Pre-check mechanisms can mitigate gas friction for retail-facing issuers.

