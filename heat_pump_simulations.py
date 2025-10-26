import pandas as pd
import time
from csv_parser import CSVParser
from data_visualizer import DataVisualizer
from heat_pump_model import HeatPumpModel


class HeatPumpSimulations:
    """Class to run heat pump simulations."""
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.csv_parser = CSVParser(file_path=self.csv_path)
        self.heat_pump = HeatPumpModel()
        self.raw_data = None
        self.cleaned_data = None
        self.simulation_data = None
        self.data_frame_summaries = None
        self.init_summaries()
        self.data_columns = [
                'Date & Time',                       
                'Coefficient of Performance', 
                'Compressor Power (kW)', 
                'Evaporator Heat Load (kW)', 
                'Condenser Heat Output (kW)', 
                'Isentropic Efficiency', 
                'Source Inlet Temp (C)', 
                'Compressor Pressure Ratio']
    
    def init_summaries(self):
        """Initialize data frame summaries."""
        self.data_frame_summaries = pd.DataFrame(columns = [
                'Series Name',                       
                'Ave COP', 
                'Ave COMP_P', 
                'Ave EVAP_Q', 
                'Ave COND_Q', 
                'Ave COMP_IS_ETA', 
                'Ave SRCE_T_IN', 
                'Ave COMP_PR'])

    def add_summary_row(self, series_name: str, data: pd.DataFrame):
        """Add a summary row to the data frame summaries."""
        ave_COP = data['Coefficient of Performance'].mean()
        ave_COMP_P = data['Compressor Power (kW)'].mean()
        ave_EVAP_Q = data['Evaporator Heat Load (kW)'].mean()
        ave_COND_Q = data['Condenser Heat Output (kW)'].mean()
        ave_COMP_IS_ETA = data['Isentropic Efficiency'].mean()
        ave_SRCE_T_IN = data['Source Inlet Temp (C)'].mean()
        ave_COMP_PR = data['Compressor Pressure Ratio'].mean()

        self.data_frame_summaries.loc[len(self.data_frame_summaries)] = [
            series_name,
            ave_COP,
            ave_COMP_P,
            ave_EVAP_Q,
            ave_COND_Q,
            ave_COMP_IS_ETA,
            ave_SRCE_T_IN,
            ave_COMP_PR
        ]

    def start(self):
        """Start the heat pump simulation process."""

        # read data from CSV
        print("\n********** Reading and cleaning raw data ************")        
        self.raw_data = self.csv_parser.read_csv()
        print(f"Loaded data with {len(self.raw_data)} rows from {self.csv_path}")
        
        # create visualizer
        self.visualizer = DataVisualizer(data = self.raw_data)

        # clean data based on minimum criterion
        min_snk_Q_threshold = 700.0
        self.cleaned_data = self.visualizer.clean_data_minimum(column_criteria='snk_Q', min_threshold = min_snk_Q_threshold)
        print(f"Retained {len(self.cleaned_data)} rows of data after cleaning snk_Q >= {min_snk_Q_threshold}")
        
        # Apply second filter to the already filtered data
        min_T_threshold = 50.0
        self.cleaned_data = self.cleaned_data[self.cleaned_data['src_T_in'] >= min_T_threshold]
        print(f"Retained {len(self.cleaned_data)} rows of data after cleaning src_T_in >= {min_T_threshold}")
        
        # show design parameters of heat pump model
        print("\n********** Heat Pump Design Parameters ************")
        measures = self.heat_pump.quiet_solve()
        self.visualizer.print_dictionary(data_dict = measures)

        # run simulations on cleaned dataset, do sampling every n intervals to shorten test time
        print("\n********** Performing Simulations on Data *********")
        self.run_simulations_n_intervals_dataset(n_intervals = 15)
        print(self.simulation_data.head())

        # plot simulation results
        print("\n********** Plotting Simulation Data ***************")
        self.visualizer.data = self.simulation_data
        self.visualizer.plot_time_series(columns = ['Coefficient of Performance'],
                                        title = "Heat Pump Coefficient of Performance Over Time",
                                        xlabel = "Date & Time",
                                        ylabel = "Coefficient of Performance",
                                        img_file = "hp_cop_time_series.png")         
        print("Coefficient of Peformance Plot Generated : Saved hp_cop_time_series.png")
        self.visualizer.plot_time_series(columns = ['Compressor Power (kW)'], 
                                        title = "Heat Pump Compressor Power Over Time",
                                        xlabel = "Date & Time",
                                        ylabel = "Compressor Power (kW)",
                                        img_file = "hp_compressor_power_time_series.png")
        print("Compressor Power Plot Generated : Saved hp_compressor_power_time_series.png")
        self.visualizer.plot_dual_axis_time_series( 
                                        y1_column = 'Evaporator Heat Load (kW)',
                                        y2_column = 'Condenser Heat Output (kW)',
                                        title = "Heat Pump Heat Loads Over Time",
                                        xlabel = "Date & Time",
                                        y1_label = "Heat Load (kW)",
                                        y2_label = "Heat Output (kW)",
                                        img_file = "hp_heat_loads_time_series.png")
        print("Heat Loads Plot Generated : Saved hp_heat_loads_time_series.png")        

        # simulating off-design by reducing source inlet temperature
        print("\n********** Off Design Condition : Reduced inlet temp *******")
        self.simulate_off_design_T_in_offset(offset_T_in = -5.0, n_intervals = 15)
        print(self.simulation_data.head())

        # printing summary of all simulation data frames
        print("\n********** Summary of Simulation DataFrames ***************")
        self.visualizer.print_data_frame(self.data_frame_summaries)
        print("\n********** Simulation Process Completed *******************\n")


    def simulate_off_design_T_in_offset(self, offset_T_in: float = -5.0, n_intervals: int = 50):
        """Simulate off-design by reducing source inlet temperature by a fixed amount."""
        df_sampled = self.cleaned_data.iloc[::n_intervals].copy()
        df_sampled['src_T_in'] = df_sampled['src_T_in'] + offset_T_in
        print(f"Running simulations on every {n_intervals}th row while reducing source inlet temp by {offset_T_in}, total of {len(df_sampled)} rows. Please wait...")
        self.run_simulations_on_dataset(dataset = df_sampled)
        self.add_summary_row(series_name = f"Offset T_in by {offset_T_in}C", data = self.simulation_data)        


    def run_simulations_n_intervals_dataset(self, n_intervals: int = 50):
        """Run simulations on every n-th row of the cleaned dataset."""
        df_sampled = self.cleaned_data.iloc[::n_intervals]
        print(f"Running simulations on every {n_intervals}th row, total of {len(df_sampled)} rows. Please wait...")
        self.run_simulations_on_dataset(dataset = df_sampled)
        self.add_summary_row(series_name = f"DataSet Sampled Every {n_intervals}th Row", data = self.simulation_data)


    def run_simulations_on_dataset(self, dataset: pd.DataFrame = None):
        """Run simulations on a given dataset, fill rows of the output simulation DataFrame."""
        start_time = time.time()
        self.simulation_data = pd.DataFrame(columns = self.data_columns)
        if dataset is None:
            dataset = self.cleaned_data
        for _, row in dataset.iterrows():
            src_T_in = row['src_T_in']
            snk_Q = -row['snk_Q']
            date_time = row['start measurement']
            self.heat_pump.simulate_test_data(src_T_in, snk_Q)
            measures = self.heat_pump.quiet_solve()
            if self.heat_pump.network.lin_dep:
                continue
            else:
                self.simulation_data.loc[len(self.simulation_data)] = \
                [ date_time, measures['COP'], measures['COMP_P'], measures['Q_EVAP'], measures['Q_COND'],
                  measures['COMP_IS_ETA'], measures['SRCE_T_IN'], measures['COMP_PR'] ]
        print(f"Simulations completed : processed {len(self.simulation_data)} data points.")
        end_time = time.time()
        print(f"Simulations of dataframe completed in {end_time - start_time:.2f} seconds.")


if __name__ == "__main__":
    simulation = HeatPumpSimulations(csv_path="HP_dataset.csv")
    simulation.start()