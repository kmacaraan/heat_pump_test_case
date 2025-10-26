import pandas as pd
import matplotlib.pyplot as plt

# encapsulates data visualization functionalities given a pandas DataFrame
class DataVisualizer:
    def __init__(self, data: pd.DataFrame):
        # initialize the visualizer with data
        self.data = data

    def plot(self, x_column: str, y_column: str, title: str = "", xlabel: str = "", ylabel: str = ""):
        plt.figure(figsize=(10, 6))
        plt.plot(self.data[x_column], self.data[y_column], marker='o')
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True)
        plt.show()

    def plot_time_series(self, columns = None, title = "Time Series Data", xlabel = "Date & Time", ylabel = "Values", img_file: str = "time_series_plot.png"):
        # plot 
        plt.figure(figsize=(12, 6))
        if columns is None:
            columns = self.data.columns
        self.data["date_time"] = pd.to_datetime(self.data.iloc[:,0])    # set first column as date_time
        for column in columns:
            plt.plot(self.data['date_time'], self.data[column], marker='o', label=column, linestyle = 'None')
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.legend()
        plt.grid(True)
        plt.savefig(img_file)

    def plot_dual_axis_time_series(self, y1_column: str, y2_column: str, title: str = "Dual-Axis Time Series", xlabel: str = "Date & Time", y1_label: str = "Primary Axis",
        y2_label: str = "Secondary Axis", img_file: str = "dual_axis_plot.png"
    ):
        """Plots two time series on the same x-axis but with separate y-axes."""
        # Convert x-axis to datetime if applicable
        x_data = pd.to_datetime(self.data.iloc[:,0])    # set first column as date_time        

        # Create figure and primary axis
        fig, ax1 = plt.subplots(figsize = (12, 6))

        # Plot first series
        ax1.plot(x_data, self.data[y1_column], color = 'tab:blue', marker = 'o', label = y1_column, linestyle = 'None')
        ax1.set_xlabel(xlabel)
        ax1.set_ylabel(y1_label, color = 'tab:blue')
        ax1.tick_params(axis = 'y', labelcolor = 'tab:blue')

        # Secondary axis
        ax2 = ax1.twinx()
        ax2.plot(x_data, self.data[y2_column], color = 'tab:red', marker = 'x', label = y2_column, linestyle = 'None')
        ax2.set_ylabel(y2_label, color = 'tab:red')
        ax2.tick_params(axis='y', labelcolor = 'tab:red')

        # Title and legend
        plt.title(title)
        fig.tight_layout()
        ax1.grid(True)

        # Combine legends
        lines_1, labels_1 = ax1.get_legend_handles_labels()
        lines_2, labels_2 = ax2.get_legend_handles_labels()
        ax1.legend(lines_1 + lines_2, labels_1 + labels_2, loc='best')

        plt.savefig(img_file)


    def clean_data_minimum(self, column_criteria: str, min_threshold: float):
        # remove rows where the specified column's value is below the threshold
        self.data = self.data[self.data[column_criteria] >= min_threshold]
        return self.data.copy()

    def print_data_frame(self, data_frame: pd.DataFrame = None):
        # print the data frame
        if data_frame is None:
            print("No data frame provided to print.")
            return
        print(data_frame.to_markdown(index = False))

    def print_dictionary(self, data_dict: dict = None):
        # print the dictionary
        if data_dict is None:
            print("No dictionary provided to print.")
            return
        data_frame = pd.DataFrame(list(data_dict.items()), columns=['Key', 'Value'])
        print(data_frame.to_markdown(index = False))