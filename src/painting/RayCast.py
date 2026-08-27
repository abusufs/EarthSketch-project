from typing import Optional,Tuple
from dataclasses import dataclass
import pyvista as pv
from ..core.Terrain import Terrain


@dataclass
class RaycastHit:
    """Stores result if terrain was picked successfulling"""
    world_position: Tuple[float, float, float]
    cell_row: int
    cell_col: int

class RayCast:
    """
    Wraps PyVista's picking so the rest of the program doesnt have to talk to PyVista directly. 
    Converts a screen click into a terrain grid coordinates
    """
    def __init__(self, plotter: pv.plotter, terrain_mesh: pv.PolyData, cell_spacing: float, terrain: Terrain, grid_origin: Tuple[float,float] = (0,0)):
        self._plotter = plotter #pyvista object that is rendering things and recieving mouse clicks
        self._mesh = terrain_mesh #pyvista object that represents the terrain surface
        self._origin = grid_origin #point of origin on grid [0,0]
        self._spacing = cell_spacing #space between cells
        self._on_pick_callback = None #determines whether this object can be brushed on
        self._terrain = terrain

    def pick_at_screen(self, x: int, y: int) -> Optional[RaycastHit]:
        """
        guve whatever is under the given screen pixel and convert to grid points

        called by MainWindow on mouse press/move while painting
        """
    
        picker = self._plotter.picker
        interactor = self._plotter.iren.interactor

        window_height = interactor.GetSize()[1]
        vtk_y = window_height - y

        picker.Pick(x, vtk_y, 0, self._plotter.renderer)

        if picker.GetActor() is None:
            return None  # clicked on empty space, not the terrain — not an error

        return self._world_to_hit(picker.GetPickPosition())

    def pick_at_ray(self, origin, direction) ->Optional[RaycastHit]:

    def enable(self, on_pick):
        """
        Wire up PyVista's surface point picking.
        on_pick: function that takes the point recieved fom the mouse click and does something with it
                 (e.g. a function from the brush class).
        """
        self._on_pick_callback = on_pick # a method provided from outside classes mainly brush class
        self._plotter.enable_surface_point_picking( #pyvista call that activates the click to pick behaviour of the rendering window
            callback = self._handle_pick, #what pyvista calls anytime a click occurs
            showmessage = False,
            left_clicking = True)

    def _world_to_hit(self,world_point) ->Optional[RaycastHit]:
        """
        converts the point click coords to points on the terrain grid and returns the RayCasthit
        """
        x,y,z = world_point #point that is clicked
        #converts to points on the grid
        col = round((x-self._origin[0]) / self._spacin) 
        row = round((y-self._origin[1]) / self._spacing)

        #check they are on the grid
        if row<0 or col < 0 or col >= Terrain.getDimensions()[0] or row >= Terrain.getDimensions()[1]:
            return None
            
            

        #return raycasthit
        return RaycastHit(
            world_position=(x, y, z),
            cell_row=row,
            cell_col=col,
        ) 

    def _handle_pick(self , world_point):
        """PyVista gives us a world position; convert to grid points."""
        hit = self._world_to_hit(world_point) #get point from clicking
        if hit and self._on_pick_callback: #checks hit isnt empty and tehre is a function in on_pick_callback
            self._on_pick_callback(hit) #calls chosen function on hit if true

    def pick_at_ray(self,origin, direction):
        points,_ = self._mesh.ray_trace(origin,direction)
        if len(points) == 0:
            return None
        return self._world_to_hit(points[0])