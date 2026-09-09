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
        guive whatever is under the given screen pixel and convert to grid points

        called by MainWindow on mouse press/move while painting
        """
    
        picker = self._plotter.picker #get PyVistas VTK picker engine 
        interactor = self._plotter.iren.interactor# as well as the window interactor

        window_height = interactor.GetSize()[1] #gets windows height
        vtk_y = window_height - y #flips the screen coordinates as top-left is (0,0) while bottom-left is (0,0) for VTK

        picker.Pick(x, vtk_y, 0, self._plotter.renderer) #Runs pick calc at th screen pixel

        if picker.GetActor() is None:
            return None  # check if clicked on empty space

        return self._world_to_hit(picker.GetPickPosition())
    

    def _world_to_hit(self,world_point) ->Optional[RaycastHit]:
        """
        converts the point click coords to points on the terrain grid and returns the RayCasthit
        """
        x,y,z = world_point #point that is clicked
        #converts to points on the grid
        col = round((x-self._origin[0]) / self._spacing) 
        row = round((y-self._origin[1]) / self._spacing) #calculating grid indices

        dim = self._terrain.getDimensions() #terrain grid bounds


        #check they are on the grid
        if row<0 or col < 0 or col >= dim[0] or row >= dim[1]:
            return None
            
            

        #return raycasthit
        return RaycastHit(
            world_position=(x, y, z),
            cell_row=row,
            cell_col=col,
        ) 

    
    def pick_at_ray(self,origin, direction):
        """
        alternative ray-tracing hit test that casts straight line from a 3d origin point to see
        where ot hits the target
        """
        points,_ = self._mesh.ray_trace(origin,direction)
        if len(points) == 0:
            return None
        return self._world_to_hit(points[0])