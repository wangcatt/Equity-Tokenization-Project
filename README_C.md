# Monte Carlo Simulation and Interactive Sandbox

## 1. Overview

This module implements the simulation and evaluation component of the equity tokenization project. It investigates how different compliance mechanisms affect transaction success rates, estimated transaction costs, and failure patterns under different investor eligibility conditions.

Four simplified equity tokenization architectures are evaluated:

- **ERC20:** An unrestricted transfer baseline without additional compliance checks.
- **ERC1400:** A partition-based architecture that requires the sender to belong to the `GENERAL` partition.
- **ERC3643:** An eligibility-based architecture that checks sender revocation status, sender lock-up status, and receiver approval and revocation status.
- **HYBRID:** A combined architecture that checks the sender's `GENERAL` partition and approval status, as well as the receiver's approval status.

The main functions of this module include:

- Investor population generation.
- Compliance rule evaluation.
- Randomized transaction generation.
- Multi-seed Monte Carlo experiments.
- Gas consumption estimation.
- Parameter sensitivity analysis.
- Interactive simulation through Streamlit.

**Scope:** This module focuses on the Python-based simulation and evaluation system developed by Member C. It does not independently implement or deploy the Solidity smart contracts developed by other team members.

---

## 2.  Main Components 

| File | Description |
|---|---|
| `simulation/ config.py` | Defines simulation parameters, default ratios, Gas cost assumptions, and random seed settings.|
| `simulation/ compliance.py` | Implements transfer compliance checks for the four architectures. |
| `simulation/ monte_carlo.py` | Generates investors and transactions, executes Monte Carlo simulations, and calculates performance metrics. |
| `dashboard/ app.py` | Provides an interactive interface for configuring and running simulations. |
| `simulation_results/` | Stores detailed transaction-level and aggregated simulation results and parameter sensitivity analysis results. |

---

## 3. Requirements

### 3.1 Software Requirements

- Python 3.10 or later
- pip
- Git

### 3.2 Python Dependencies 

Install the dependencies using the project's `requirements.txt` file:

```bash
pip install -r requirements.txt
```
---

## 4. Installation and Environment Setup 

### Step 1: Clone the Repository 

### Step 2: Create a Virtual Environment 

### Step 3: Install Dependencies 

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Verify the Environment 

```bash
python --version
pip list
```

---

## 5. Configuration

The simulation parameters are defined in `config.py`.

The default configuration includes:

| Parameter | Default Value | Description |
|---|---:|---|
| `NUM_INVESTORS` | 1,000 | Number of investors in each simulated population. |
| `NUM_TRANSACTIONS` | 1,000 | Number of transfer attempts per simulation run. |
| `RANDOM_SEED` | 42 | Default random seed. |
| `DEFAULT_WHITELIST_RATIO` | 0.7 | Default proportion of approved investors. |
| `DEFAULT_LOCKUP_RATIO` | 0.2 | Default proportion of investors assigned a lock-up condition. |
| `DEFAULT_REVOKED_RATIO` | 0.1 | Default proportion of revoked investors. |
| `NUM_SEEDS` | 30 | Number of independent simulation runs. |
| `FAILED_TX_GAS_RATIO` | 0.6 | Assumed Gas consumption ratio for failed transactions. |

### Baseline Gas Cost Assumptions

| Architecture | Baseline Gas Cost |
|---|---:|
| ERC20 | 52,143 |
| ERC1400 | 80,306 |
| ERC3643 | 61,192 |
| HYBRID | 70,000 |

**Note：**

These Gas values are predefined simulation parameters rather than actual measurements obtained from blockchain execution.

---

## 6. Run Monte Carlo Simulation

Run the multi-seed experiment to compare the four architectures: ERC20, ERC1400, ERC3643, and HYBRID.

```bash
python monte_carlo.py
```
If the experiment is not configured to run directly from the command line, execute the main experiment function:

```python
from monte_carlo import run_multi_seed_experiment

run_multi_seed_experiment()
```

The experiment uses 30 random seeds (42–71), with 1,000 investors and 1,000 transaction attempts per architecture per seed.

---

## 7. Sensitivity Analysis 

Sensitivity analysis examines how changes in investor eligibility conditions affect transaction outcomes.
```bash
python sensitivity.py
```
---

## 8. Running the Streamlit Sandbox 

The Streamlit Sandbox provides an interactive interface for exploring simulation results under different parameter settings.

```bash
streamlit run streamlit_app.py
```

After starting the application, Streamlit will display a local URL. Open this URL in a web browser. Users can select an architecture, adjust simulation parameters, run simulations, and view the results.

---

## 9. Compilation and Deployment Scope 

This module is implemented as a Python-based simulation and interactive analysis tool.

It does not contain an independently deployable Solidity smart contract. Therefore, Solidity compilation and blockchain deployment are outside the scope of this individual contribution.

The relevant setup and execution procedures are:

| Requirement | Procedure |
|---|---|
| Python code compilation check | `python -m py_compile ...` |
| Environment setup | Create a virtual environment and install dependencies. |
| Simulation execution | Run the Monte Carlo experiment. |
| Interactive application deployment | Launch the Streamlit application locally or deploy it through a supported Streamlit hosting environment. |

The Solidity smart contracts and their blockchain deployment procedures belong to the corresponding smart-contract implementation component of the group project.

---

## 10. Author's Contribution 

**Member C — Simulation, Sensitivity Analysis, and Interactive Sandbox**

The individual contribution covered by this module includes:

- Implementing investor population generation and transaction simulation.
- Developing the compliance evaluation workflow used by the simulator.
- Implementing multi-seed Monte Carlo experiments.
- Evaluating transaction success rates, failure counts, and estimated Gas consumption.
- Conducting whitelist ratio and lock-up ratio sensitivity analysis.
- Developing the Streamlit Sandbox for interactive parameter exploration and result visualization.

This module provides an experimental framework for comparing the effects of different simplified compliance architectures on simulated transaction outcomes.

