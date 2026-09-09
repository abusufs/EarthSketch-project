from typing import Optional,Tuple
from dataclasses import dataclass
import pyvista as pv
from ..core.Terrain import Terrain
import numpy as np
import math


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
        
        self._origin = grid_origin #point of origin on grid [0,0]
        self._spacing = cell_spacing #space between cells
        
        self._terrain = terrain
        self._elev = terrain.get_elevation_grid_numpy()

    def pick_at_screen(self, x: int, y: int) -> Optional[RaycastHit]:
        """
        guive whatever is under the given screen pixel and convert to grid points

        called by MainWindow on mouse press/move while painting
        """
        origin,direction =self._screen_to_ray(x,y)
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

    def normalize(v: np.ndarray) -> np.ndarray:
        return v / np.linalg.norm(v)

    def _screen_to_ray(self,x,y) -> Tuple[np.ndarray, np.ndarray] :
        focal_point = np.array(self._plotter.camera.focal_point)
        position = np.array(self._plotter.camera.position)
        up = np.array(self._plotter.camera.up)

        forward = self.normalize(focal_point-position) #direction camera looking
        right = self.normalize(np.cross(forward,up)) # camera's right
        true_up = self.normalize(np.cross(right,forward)) #camera's true up

        width,height = self._plotter.camera.iren.interactor.GetSize()
        normdevice_x =2*(x/width)-1 
        normdevice_y=1-(2*y/height)

        view_angle = self._plotter.camera.view_angle
        tan_fov = math.tan(math.radians(view_angle)/2)

        aspect = width/height

        direction = forward + right*(normdevice_x * tan_fov *aspect) + true_up*(normdevice_y * tan_fov)
        ray_direction = self.normalize(direction)
        ray_origin = position

        return ray_origin,ray_direction

    def bilinear_height(self,x,y):
        W,H = self._terrain.getDimensions()
        gx, gy = x / self._spacing, y / self._spacing        # world coords -> fractional grid coords
        x0, y0 = int(np.floor(gx)), int(np.floor(gy))   # which cell contains this point

        if x0 <0 or y0 < 0 or x0 >= W-1 or y0>= H-1:
            return None
        
        tx, ty = gx - x0, gy - y0                # fractional position *within* that cell, both in [0,1)
        h00, h10 = self._elev[y0][x0],   self._elev[y0][x0+1]     # 4 corner heights of the cell
        h01, h11 = self._elev[y0+1][x0], self._elev[y0+1][x0+1]
        h0 = h00*(1-tx) + h10*tx     # interpolate along the top edge
        h1 = h01*(1-tx) + h11*tx     # interpolate along the bottom edge
        return h0*(1-ty) + h1*ty     # interpolate between those two results

    def intersect_heightfield(self,origin,direction,t_max):
        W,H = self._terrain.getDimensions()
        gx,gy = origin[0]/self._spacing,origin[1]/self._spacing
        cell_x,cell_y = np.floor(gx),np.floor(gy)

        step_x =1 if direction[0] >0 else -1
        step_y = 1 if direction[1] >0 else -1
        

        t_max_x =0
        t_max_y=0
        t_delta_x = np.inf if direction[0]==0 else self._spacing/ np.abs(direction[0])
        t_delta_y = np.inf if direction[1]==0 else self._spacing/ np.abs(direction[1])

        t=0
        while t < t_max:
            if  (0 <= cell_y < H) and  (0 <= cell_x < W):
                t_next = min(t_max_x, t_max_y)
