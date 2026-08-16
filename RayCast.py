from typing import Optional,Tuple
from dataclasses import dataclass
import pyvista as pv
from Terrain import Terrain


@dataclass
class RayCast:
    """
    Wraps PyVista's picking so the rest of the program doesnt have to talk to PyVista directly. 
    Converts a screen clok into a terrain grid coordinates
    """
    def __init__(self, plotter: pv.plotter, terrain_mesh: pv.PolyData, grid_origin: Tuple[float,float],cell_spacing: float):
        self._plotter = plotter #pyvista object that is rendering things and recieving mouse clicks
        self._mesh = terrain_mesh #pyvista object that represents the terrain surface
        self._origin = grid_origin #point of irigin on grid [0,0]
        self._spacing = cell_spacing #space between cells
        self._on_pick_callback = None #determines whether this object can be brushed on

    def enable(self, on_pick):
        """
        Wire up PyVista's surface point picking.
        on_pick: function that takes the recieved fom the mouse click and does something with it
                 (e.g. a function from the brush class).
        """
        self._on_pick_callback = on_pick
        self._plotter.enable_surface_point_picking(
            callback = self._handle_pick,
            showmessage = False
            left_clicking = True)

    def world_to_hit(self,world_point) ->Optional[Tuple]:
        x,y,z = world_point
        col = round((x-self._origin[0] / self._spacing))
        row = round((x-self._origin[1] / self._spacing))

        if row<0 or col < 0 or row >= Terrain.getDimensions[0] or col >= Terrain.getDimensions[1]:
            raise ValueError(f"Grid values are not within bounds ,({row,col})")
            return None

        return [(x,y,z),row,col]    

    def handle_pick(self , world_point):
        hit = self.world_to_hit(world_point)
        if hit and self._on_pick_callback:
            self._on_pick_callback(hit)