"""
TerrainLoader module for loading .elv files into Terrain objects.
Also supports validation, error handling, and security checks.

Assumes the elv file is in this format:

width height spacing latitude - header

elevation elevation elevation... - elevation data
elevation elevation elevation...

"""
# TODO: maybe add support for .csv files later if needed


import os # for file operations and path checking
import re # for whitespace handling and pattern matching
from typing import List, Union # for type hints
from pathlib import Path # object-oriented path handling (cleaner than os.path)


from .Terrain import Terrain 

class TerrainLoadError(Exception): # custom exception for terrain loading errors
    pass
    

class TerrainLoader:
    """
    Handles loading Terrain objects from .elv files.
    Uses static methods for file operations so we dont need to instantiate.
    """
    
    @staticmethod # allow calling TerrainLoader.load("file.elv") directly
    
    def load(file_path: Union[str, Path]) -> Terrain:
        
        file_path = Path(file_path) # convert to Path object if string
        
        # SECURITY & VALIDATION CHECKS
        
        # 1. check file exists
        if not file_path.exists():
            raise TerrainLoadError("File not found: " + str(file_path))
        # returns True if the file or directory exists
        
        # 1. check its a file (not a directory)
        if not file_path.is_file():
            raise TerrainLoadError("Path is a directory, not a file: " + str(file_path))
        
        # 2. check file size is manageable
        file_size = file_path.stat().st_size
        # .stat() returns file info (size, permissions, etc.)
        # .st_size is the file size in bytse
        
        if file_size == 0: # no data available
            raise TerrainLoadError("File is empty: " + str(file_path))
        
        # 3. check file extension
        if file_path.suffix.lower() != '.elv':
            # .suffix gets file extension (e.g., ".txt")
            print("Warning: File extension is '" + file_path.suffix + "', expected '.elv'")
            # tell user the extension is unusual
        
        # READ & PARSING
        # we know file is safe now, so we can work with it
        
        try:
            # try-except block catches any errors during loading
            
            with open(file_path, 'r', encoding='utf-8') as file:
                # open file in read ('r') mode using UTF-8 encoding
                # file closes automatically when we exit this block
                # encoding='utf-8' handles special characters properly
                # 'as file' allows a file object variable
                
                header_line = file.readline().strip()
                # .strip() removes whitespace and newline characters
                # should be "width height spacing latitude"
                
                if not header_line: # if header_line is empty, file has no content
                    raise TerrainLoadError("File is empty or missing header")
                
                # Parse header
                header_parts = header_line.split()
                # splits on whitespace and creates array
                
                if len(header_parts) != 4: # there must be exactly 4 numbers in header
                    raise TerrainLoadError(
                        "Invalid header. Expected 'width height spacing latitude', "
                        "got " + str(len(header_parts)) + " values"
                    )
                
                try:
                    width = int(header_parts[0])
                    # parse first value as number of columns
                    
                    height = int(header_parts[1])
                    # parse second value as number of rows
                    
                    spacing = float(header_parts[2])
                    # parse third value as meters per cell
                    
                    latitude = float(header_parts[3])
                    # parse fourth value as geographic loc
                    
                except ValueError as e:
                    raise TerrainLoadError("Header contains invalid numeric values: " + str(e))
                
                # validate header values
                if width <= 0 or height <= 0:
                    raise TerrainLoadError("Width (" + str(width) + ") and height (" + str(height) + ") must be positive")
                # terrain obvously cant have zero or negative dimensions
                
                if spacing <= 0:
                    raise TerrainLoadError("Grid spacing (" + str(spacing) + ") must be positive")
                
                if not (-90 <= latitude <= 90):
                    raise TerrainLoadError("Latitude " + str(latitude) + " must be between -90 and 90")
                # only valid latitude range is -90 to 90 degrees
                # this is a universal geography rule
                
                # remaining data
                all_values = []
                
                line_number = 1  
                # track line numbers 
                
                for line in file:
                    # loop through every remaining line in the file
                    
                    line_number += 1
                    # increment line counter
                    
                    line = line.strip()
                    # remove whitespace and newlines
                    
                    # skip any empty lines
                    if not line:
                        continue
                        # go to next iteration
                    
                    # Split by whitespace
                    parts = re.split(r'\s+', line)
                    # re.split(pattern, string) splits by regular expression
                    # r'\s+' means "one or more whitespace characters"
                    # handles spaces, tabs, multiple spaces, etc.
                    
                    for part in parts:
                        if part:  # skip any empty strings
                            try:
                                all_values.append(float(part))
                                # convert each number to float and add to list
                            except ValueError:
                                raise TerrainLoadError(
                                    "Line " + str(line_number) + ": Invalid number '" + part + "'"
                                )
                            # if any conversion fails, tell user which line
                
                # check we have expected number of values
                expected_count = width * height
                
                actual_count = len(all_values)
                # how many values we actually got
                
                if actual_count != expected_count:
                    raise TerrainLoadError(
                        "Expected " + str(expected_count) + " elevation values, got " + str(actual_count) + ". "
                        "Check that the file contains " + str(height) + " rows of " + str(width) + " values."
                    )
                # counts dont match = file is corrupted or wrong format
    
                elevations = []
                
                idx = 0
                # index into flat list of values
                
                for row in range(height):
                    # for each row (0 to height-1)
                    
                    row_values = []
                    
                    for col in range(width):
                        # for each column (0 to width-1)
                        
                        row_values.append(all_values[idx])
                        # get next value from flat list
                        idx += 1
                        # move to next index
                    
                    elevations.append(row_values)
                    # add this row to the 2D grid
                
                # Create and return Terrain object
                terrain = Terrain(width, height, spacing, latitude, elevations)
                
                return terrain
                # return loaded Terrain object
                
        except OSError as e:
            raise TerrainLoadError("Error reading file: " + str(e)) # OS-level error (permissions, disk full, etc.)
        
        except UnicodeDecodeError as e:
            raise TerrainLoadError("File encoding error (try saving as UTF-8): " + str(e))