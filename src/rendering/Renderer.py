""" Renderer.py
    Managing the PyVista mesh and its visual appearance.
"""

import pyvista as pv # 3D rendering interface
import numpy as np # fast arr computation
from typing import Optional # allows for easy visual representstion
from ..core.Terrain import Terrain # Terrain obj
from pyvistaqt import QtInteractor #Qt widget for plotting


class Renderer:
    """ Managing the PyVista mesh and its visual appearance. """

    def __init__(self,parent = None):
        self.plot = QtInteractor(parent) # 3D placeholder
        self.terrain: Optional[Terrain] = None # if not terrain then none
        self.mesh: Optional[pv.PolyData] = None # 3d data net made of  squares & points
        self.actor: Optional[pv.Actor] = None # actor=deafault model
        self.base_mesh: Optional[pv.PolyData] = None 
        self.base_actor: Optional[pv.Actor] = None 

    @property
    def interactor(self):
        return self.plot.interactor

    
    def set_terrain(self, terrain: Terrain) -> None:
        self.terrain = terrain
        # use elements of terrain to develop the rest
        self._build_mesh()
        self._build_base()
        self._update_colours()
        self._add_to_plot()

    def _build_mesh(self) -> None:
        if self.terrain is None: # ensure order is smooth
            return

        width = self.terrain.width # taking teerain prop. from terrain
        height = self.terrain.height
        spacing = self.terrain.spacing
        elev = np.array(self.terrain.elevations, dtype=np.float32) # take elev and turn into floating numpy arr to insert into elevations variable

        x_list = np.arange(width) * spacing # scaling arrs
        y_list = np.arange(height) * spacing
        xx, yy = np.meshgrid(x_list, y_list, indexing='xy') # making 2d xx & yy tables
        z = elev

        points = np.stack([xx, yy, z], axis=-1).reshape(-1, 3) # 3d points , flattened for mesh input
        squares = [] # squares area in mesh
        for row in range(height - 1):
            for col in range(width - 1): # terate every point in grid
                idx = row * width + col
                i0 = idx # four corners
                i1 = idx + 1
                i2 = idx + width 
                i3 = idx + width + 1
                squares.extend([4, i0, i1, i3, i2]) # add each squarre to squareslist with number of corners in front

        
        self.mesh = pv.PolyData(points, squares)  # pyvista now builds the 3D mesh for us , using the points and squares

    def _build_base(self) -> None:
        """Build a solid block beneath the terrain surface, representing depth."""
        if self.terrain is None or self.mesh is None:
            return

        width = self.terrain.width
        height = self.terrain.height
        spacing = self.terrain.spacing
        elev = np.array(self.terrain.elevations, dtype=np.float32)
        base_depth =5.0
        base_z = float(elev.min())-base_depth

        x_list = np.arange(width) * spacing
        y_list = np.arange(height) * spacing

        trim_plane = pv.Plane(
            center=(x_list.mean(), y_list.mean(), base_z),
            direction=(0, 0, 1),
            i_size=x_list.max() * 1.1,
            j_size=y_list.max() * 1.1,
        )

        self.base_mesh = self.mesh.extrude_trim((0, 0, -1), trim_plane, capping="intersection")


    def _compute_face_colours(self) -> np.ndarray:
        if self.terrain is None: 
            return np.empty((0, 3), dtype=np.float32)

        sand = np.array(self.terrain.sand, dtype=np.float32) # convert the soil percentages spreadhseet to numpy arrs snd give the the soil 
        silt = np.array(self.terrain.silt, dtype=np.float32)
        clay = np.array(self.terrain.clay, dtype=np.float32)

        height, width = sand.shape  # sand is (height, width) 
        no_cells = (height - 1) * (width - 1) # no_cells = no. of cells in  2d grid
        
        colours = np.empty((no_cells, 3), dtype=np.float32)

        cell_index = 0
        for row in range(height - 1):
            for col in range(width - 1):
                colours[cell_index] = [sand[row, col] / 100.0, silt[row, col] / 100.0, clay[row, col] / 100.0,]
                cell_index += 1
        return colours

    def _update_colours(self) -> None:
        if self.mesh is None or self.terrain is None:
            return
        colours = self._compute_face_colours() # compute colours fast
        self.mesh.cell_data['RGB'] = colours  

    def update_colours(self) -> None:
        
        self._update_colours()
        
        if self.actor is not None:
            self.plot.render()

    def _add_to_plot(self) -> None:
        if self.mesh is None:
            return
        
        if self.actor is not None:
            self.plot.remove_actor(self.actor) # remove old image

        if self.base_actor is not None:
            self.plot.remove_actor(self.base_actor) # remove old image

        if self.base_mesh is None:
                    return
        self.base_actor = self.plot.add_mesh( self.base_mesh, color = '#6b4a2f', show_edges=False, smooth_shading=False,)

        self.actor = self.plot.add_mesh( self.mesh, scalars='RGB', rgb=True, show_edges=False, smooth_shading=True,) # smooth imaging, not showing edges
        
        self.plot.render() # push out new image

    def update_elevations(self) -> None:
        if self.terrain is None:
            return
        
        if self.actor is not None:
            self.plot.remove_actor(self.actor)
            self.actor = None
        if self.base_actor is not None:
            self.plot.remove_actor(self.base_actor)
            self.base_actor = None
            
        self.mesh = None
        self.base_mesh = None
        self._build_mesh()
        self._build_base()
        self._update_colours()
        self._add_to_plot()

# clear rendered view
    def clear_terrain(self) -> None:
        if self.actor is not None:
            self.plot.remove_actor(self.actor)
            self.actor = None
        if self.base_actor is not None:
            self.plot.remove_actor(self.base_actor)
            self.base_actor = None
        self.terrain = None
        self.mesh = None
        self.base_mesh = None
        self.plot.render()
