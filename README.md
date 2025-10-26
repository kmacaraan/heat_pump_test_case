# Heat Pump Test Case Simulation

A heat pump simulation project using the TesPy library for thermodynamic modeling and analysis. This project simulates a vapor-compression heat pump cycle with use of a given input/output dataset to determine thermodynamic conditions in the heat pump.

## Table of Contents

- [Project Overview](#project-overview)
- [Model Architecture](#model-architecture)
- [Parameter Definitions](#parameter-definitions)
- [Simulation Logic](#simulation-logic)
- [Data Processing Pipeline](#data-processing-pipeline)
- [Visualization Capabilities](#visualization-capabilities)
- [Installation and Usage](#installation-and-usage)
- [File Structure](#file-structure)
- [Example Outputs](#example-outputs)

## Project Overview

This project implements a heat pump simulation system that:

- Models a vapor-compression heat pump cycle using TesPy thermodynamic library
- Processes a given dataset with heat source and heat sink conditions retrieved from a CSV
- Performs both design-point and some off-design simulations
- Generates performance analysis and visualizations

The simulation is based on the TesPy heat pump example from the official documentation, modified with external dataset processing and analysis capabilities.

## Model Architecture

### Heat Pump Cycle Components

The heat pump model implements a standard vapor-compression cycle with the following components:

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│ Evaporator  │───▶│ Compressor  │───▶│ Condenser   │
│             │    │             │    │             │
└─────────────┘    └─────────────┘    └─────────────┘
       ▲                                     │
       │                                     ▼
┌─────────────┐                    ┌─────────────┐
│ Cycle       │◀───────────────────│ Expansion   │
│ Closer      │                    │ Valve       │
└─────────────┘                    └─────────────┘
```
Note: For the purpose of simplicity, TesPy SimpleHeatExchangers where used instead of HeatExchangers for the condenser and evaporator. The conditions in the heat source and heat sink loops where then determined using heat balance around these components.


**Component Details:**

1. **Evaporator**: Absorbs heat from the heat source water at 60°C (typically in the dataset) inlet, 20°C outlet (fixed based on data)
2. **Compressor**: Compresses refrigerant vapor with configurable isentropic efficiency
3. **Condenser**: Rejects heat to the heat sink (water at 60°C inlet, 90°C outlet). Most likely set points based on fixed values in dataset.
4. **Expansion Valve**: Reduces pressure and temperature of refrigerant
5. **Cycle Closer**: Connects the cycle components in a closed loop

### Network Configuration

The model uses TesPy's Network class with the following unit system:
- Temperature: °C
- Pressure: bar
- Enthalpy: kJ/kg
- Heat: kW
- Power: kW

## Parameter Definitions

### HeatPumpDesign Class

The `HeatPumpDesign` dataclass defines all design parameters for the heat pump model:

#### Refrigerant Properties
- **`refrigerant`**: Working fluid (default: 'R134a')

#### Heat Source Parameters (Evaporator Side)
- **`srce_fluid`**: Source fluid type (default: 'water')
- **`srce_T_in`**: Source inlet temperature [°C] (default: 60°C)
- **`srce_T_out`**: Source outlet temperature [°C] (default: 20°C)
- **`srce_P`**: Source pressure [bar] (default: 2 bar)
- **`srce_m`**: Source mass flow rate [kg/s] (default: 2 kg/s)
- **`source_Cp`**: Source specific heat capacity [kJ/kg·K] (default: 4.18 kJ/kg·K)

#### Heat Sink Parameters (Condenser Side)
- **`sink_fluid`**: Sink fluid type (default: 'water')
- **`sink_T_in`**: Sink inlet temperature [°C] (default: 60°C)
- **`sink_T_out`**: Sink outlet temperature [°C] (default: 90°C)
- **`sink_P`**: Sink pressure [bar] (default: 2.0 bar)
- **`sink_m`**: Sink mass flow rate [kg/s] (default: 2.0 kg/s)

#### Compressor Parameters
- **`comp_eta_is`**: Isentropic efficiency (default: 0.85)

#### Condenser Parameters
- **`cond_out_heat`**: Condenser heat output [kW] (default: -1000.0 kW)
- **`cond_out_T`**: Condenser outlet temperature [°C] (default: 80.0°C)
- **`cond_p_ratio`**: Condenser pressure ratio (default: 1.0)

#### Evaporator Parameters
- **`evap_out_T`**: Evaporator outlet temperature [°C] (default: 20.0°C)
- **`evap_p_ratio`**: Evaporator pressure ratio (default: 1.0)

## Simulation Logic

### Design Point Simulation

The model performs design-point calculations by:

1. **Setting Refrigerant Properties**: Specifies R134a as the working fluid
2. **Defining State Points**:
   - Evaporator outlet: Saturated vapor (x=1) at 20°C
   - Condenser outlet: Saturated liquid (x=0) at 80°C
3. **Component Specifications**:
   - Condenser: Fixed heat output (-1000 kW) and pressure ratio
   - Evaporator: Calculated heat load based on source conditions
   - Compressor: Fixed isentropic efficiency (0.85)

Note: The above conditions were the main basis of the calculations for the design-point. The above does not necessarily follow the behavior of the dataset and thus the fluid heat source input temperature was calculated to match above conditions.

### Off-Design Simulations

The model supports a few off-design simulation modes.
Each mode must be called one at a time before a call to solve (or quiet_solve).
Attributes are unset to fulfill degrees of freedom requirements and not cause non-convergence to a solution.

#### 1. Evaporator Heat Load Variation
```python
def simulate_Q_evap_input(self, Q_evap: float):
    """Vary the evaporator heat load."""
    self.cond.set_attr(Q=None)
    self.evap.set_attr(Q=Q_evap)
```

#### 2. Compressor Efficiency Variation
```python
def simulate_IS_comp_input(self, eta_is: float):
    """Vary the isentropic efficiency of the compressor."""
    self.comp.set_attr(eta_s=eta_is)
```

#### 3. Source Temperature Variation
```python
def simulate_T_in_source(self, T_in_source: float):
    """Vary the inlet temperature of the heat source."""
    delta_T = T_in_source - self.design.srce_T_out
    new_Q_evap = self.design.srce_m * self.design.source_Cp * delta_T
    self.evap.set_attr(Q=new_Q_evap)
```

#### 4. DataSet Simulation
```python
def simulate_test_data(self, T_in_source: float, Q_cond: float):
    """Set test data for source inlet temperature and condenser heat output."""
    delta_T = T_in_source - self.design.srce_T_out
    new_Q_evap = self.design.srce_m * self.design.source_Cp * delta_T
    self.cond.set_attr(Q=Q_cond)
    self.evap.set_attr(Q=new_Q_evap)
```
Note: The data set simulation was performed by matching/consolidating both the heat source and heat sink data based on their timestamps. Fixing the heat source and heat sink conditions (src_T_in, src_T_out, src_m, Q_evap) fixed the conditions in the compressor. This caused simulation values to be somewhat unrealistic (COP < 2, IS_ETA < 0.40). For the purpose of the simulation, these were retained. Some design settings could possibly be tweaked to make this more acceptable.

### Performance Metrics

The model calculates and tracks the following performance metrics:

- **COP (Coefficient of Performance)**: `|Q_cond| / P_comp`
- **Compressor Power**: `P_comp` [kW]
- **Evaporator Heat Load**: `Q_evap` [kW]
- **Condenser Heat Output**: `Q_cond` [kW]
- **Compressor Isentropic Efficiency**: `η_s`
- **Heat Source Inlet Temperature**: Calculated from heat balance in the evaporator, water as the heat source fluid
- **Compressor Pressure Ratio**: `PR_comp`

## Data Processing Pipeline

### 1. Data Loading (`CSVParser`)
- Reads CSV files with configurable delimiters and headers
- Handles file existence validation
- Returns pandas DataFrame for further processing

### 2. Data Cleaning (`DataVisualizer`)
- **Minimum Threshold Filtering**: Removes data points below specified thresholds to minimize non-convergence
  - Default: `snk_Q >= 700.0 kW` (condenser heat output), removed zero instances which were deemed abnormal conditions
  - Default: `src_T_in >= 50.0°C` (heat water source inlet temperature), removed negative values deemed abnormal conditions
- **Data Validation**: Ensures data quality for simulation accuracy

### 3. Simulation Execution (`HeatPumpSimulations`)
- **Sampling Strategy**: Processes every nth row to reduce computational time
- **Batch Processing**: Runs simulations on cleaned datasets
- **Error Handling**: Skips simulations with linear dependencies
- **Performance Tracking**: Measures execution time and success rates

### 4. Results Aggregation
- **Summary Statistics**: Calculates average values for all performance metrics
- **Data Frame Management**: Organizes results by simulation type
- **Export Capabilities**: Saves results for further analysis

## Visualization Capabilities

### Time Series Plots
- **COP Over Time**: Coefficient of Performance trends
- **Compressor Power**: Power consumption patterns
- **Heat Loads**: Dual-axis plot showing evaporator and condenser heat loads

### Data Analysis Features
- **Statistical Summaries**: Mean values for all performance metrics
- **Data Quality Assessment**: Row counts before and after cleaning
- **Performance Comparison**: Side-by-side analysis of different simulation scenarios

## Installation and Usage

### Prerequisites
```bash
pip install tespy pandas matplotlib
```

### Running the Simulation
```python
from heat_pump_simulations import HeatPumpSimulations

# Initialize simulation with CSV data
simulation = HeatPumpSimulations(csv_path="HP_dataset.csv")

# Run complete simulation pipeline
simulation.start()
```

### Individual Component Usage
```python
from heat_pump_model import HeatPumpModel, HeatPumpDesign

# Create custom design
design = HeatPumpDesign(
    refrigerant='R134a',
    srce_T_in=65.0,
    comp_eta_is=0.90
)

# Initialize model
heat_pump = HeatPumpModel(design)

# Run simulation
heat_pump.solve()
```

## File Structure

```
heat_pump_test_case-1/
├── README.md                    # This documentation
├── HP_dataset.csv               # Dataset consolidated
├── heat_pump_model.py           # Core heat pump model and design parameters
├── heat_pump_simulations.py     # Main simulation entry point
├── csv_parser.py                # CSV data loading utilities
├── data_visualizer.py           # Data visualization and analysis tools
└── Generated Outputs:
    ├── hp_cop_time_series.png
    ├── hp_compressor_power_time_series.png
    └── hp_heat_loads_time_series.png
```

## Example Outputs

### Performance Metrics Example
```
REFRIGERANT : R134a
SRC_SNK_MEDIUM : water / water
COP : 3.41
COMP_P : 293.45
Q_EVAP : 706.55
Q_COND : -1000.00
COMP_IS_ETA : 0.85
SRCE_T_IN : 104.51
COMP_PR : 4.61
```

### Simulation Summary
```
| Series Name                    | Ave COP | Ave COMP_P | Ave EVAP_Q | Ave COND_Q | Ave COMP_IS_ETA | Ave SRCE_T_IN | Ave COMP_PR |
|-------------------------------|---------|------------|------------|------------|-----------------|---------------|-------------|
| DataSet Sampled Every 15th Row| 1.48    | 673.90     | 315.65     | -989.55    | 0.17            | 57.75         | 4.61        |
| Offset T_in by -5.0C          | 1.39    | 715.70     | 273.85     | -989.55    | 0.14            | 52.76         | 4.61        |
```

## Key Features

- **Modular Design**: Separate classes for model, simulation, parsing, and visualization
- **External Data Integration**: Processes operational data from a given CSV data set
- **Flexible Parameters**: Configurable design and operating parameters
- **Simulation Analysis**: Simulation modes and performance metrics
- **Visual Output**: Generation of performance plots
- **Performance Optimization**: Sampling strategies for large datasets

This project provides a framework for heat pump performance analysis, combining thermodynamic modeling with external data processing capabilities.
