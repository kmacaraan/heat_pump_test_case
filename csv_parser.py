import pandas as pd
import os

# parses a CSV file from a path
class CSVParser:
    def __init__(self, file_path: str, delimiter: str = ',', header: int = 0):
        self.file_path = file_path
        self.delimiter = delimiter
        self.header = header
        self.data = None

    def read_csv(self) -> pd.DataFrame:
        # returns a pandas DataFrame from a CSV file
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"The file {self.file_path} does not exist.")
        self.data = pd.read_csv(self.file_path, delimiter = self.delimiter, header = self.header)
        return self.data
