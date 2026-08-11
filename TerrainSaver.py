'''Saves Terrain data back to .elv files'''
from ctypes import Union
from dataclasses import dataclass
from pathlib import Path
from Terrain import Terrain


@dataclass
class TerrainSaveError(Exception):
    pass
      
class TerrainSaver:
    #Save all the data
    def save_All(terrain :Terrain,file_path: Union[str,Path]) -> None:
        #checking that the data us valid
        if terrain.validate_soil_data():
            lines =terrain.to_elv_format() #getting list of the data
            
            all_data = "\n".join(lines)
            file_path = Path(file_path)
            file_path.parent.mkdir(parents=True,exist_ok=True)#making directory if it doesn exist
            try:
                with open("Terrain_Data.elv", "w") as f:
                    f.write(all_data)
            except OSerror as e:
                raise TerrainSaveError(f"Error writing file: {e}")

            if not file_path.exists() or file_path.stat().st_size == 0:
                raise TerrainSaveError(f"Save verification failed: {file_path} is missing or empty")
        else:
            print("Terrain data is invalid")

    def save_Elevation_Only(terrain :Terrain,file_path: Union[str,Path]) -> None:
        if terrain.validate_soil_data():
            lines =terrain.to_elv_format()
            

            lines = lines[:1]
            elv_only_data = "\n".join(lines)
            file_path = Path(file_path)
            file_path.parent.mkdir(parents=True,exist_ok=True)
            try:
                with open("Elevation_Data.elv", "w") as f:
                    f.write(elv_only_data)
            except OSerror as e:
                raise TerrainSaveError(f"Error writing file: {e}")

            if not file_path.exists() or file_path.stat().st_size == 0:
                raise TerrainSaveError(f"Save verification failed: {file_path} is missing or empty")
        else:
            print("Terrain data is invalid")


    def save_Soil_Only(terrain :Terrain,file_path: Union[str,Path]) -> None:
        if terrain.validate_soil_data():

            lines =terrain.to_elv_format()
            

            lines = lines[0].append(lines[2:4])
            soil_only_data = "\n".join(lines)
            file_path = Path(file_path)
            file_path.parent.mkdir(parents=True,exist_ok=True)
            try:
                with open("Soil_data.elv", "w") as f:
                    f.write(soil_only_data)
            except OSerror as e:
                raise TerrainSaveError(f"Error writing file: {e}")

            if not file_path.exists() or file_path.stat().st_size == 0:
                raise TerrainSaveError(f"Save verification failed: {file_path} is missing or empty")
        else:
            print("Terrain data is invalid")

    def save_Depth_Only(terrain :Terrain,file_path: Union[str,Path]) -> None:
        if terrain.validate_soil_data():

            lines =terrain.to_elv_format()
            

            lines = lines[0].append(lines[5])
            soil_only_data = "\n".join(lines)
            file_path = Path(file_path)
            file_path.parent.mkdir(parents=True,exist_ok=True)
            try:
                with open("Depth_Data.elv", "w") as f:
                    f.write(soil_only_data)
            except OSerror as e:
                raise TerrainSaveError(f"Error writing file: {e}")

            if not file_path.exists() or file_path.stat().st_size == 0:
                raise TerrainSaveError(f"Save verification failed: {file_path} is missing or empty")
        else:
            print("Terrain data is invalid")