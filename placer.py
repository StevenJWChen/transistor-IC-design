"""
Standard Cell Placement Algorithm
Implements a simple analytical placement with legalization
"""

import math
import random
from typing import Dict, List, Tuple
from dataclasses import dataclass
from netlist_parser import Gate, Net

@dataclass
class PlacedGate:
    gate: Gate
    x: float
    y: float
    placed: bool = False

@dataclass
class PlacementSite:
    x: float
    y: float
    width: float
    height: float
    occupied: bool = False

class Placer:
    def __init__(self, chip_width: float = 100.0, chip_height: float = 100.0):
        self.chip_width = chip_width
        self.chip_height = chip_height
        self.placed_gates: Dict[str, PlacedGate] = {}
        self.placement_sites: List[List[PlacementSite]] = []
        self.site_width = 1.0
        self.site_height = 2.0
        self._initialize_placement_sites()
    
    def _initialize_placement_sites(self):
        """Create a regular grid of placement sites"""
        rows = int(self.chip_height / self.site_height)
        cols = int(self.chip_width / self.site_width)
        
        for row in range(rows):
            site_row = []
            for col in range(cols):
                site = PlacementSite(
                    x=col * self.site_width,
                    y=row * self.site_height,
                    width=self.site_width,
                    height=self.site_height
                )
                site_row.append(site)
            self.placement_sites.append(site_row)
    
    def place_gates(self, gates: Dict[str, Gate], nets: Dict[str, Net]) -> Dict[str, PlacedGate]:
        """
        Two-phase placement:
        1. Global placement using analytical method
        2. Detailed placement with legalization
        """
        # Phase 1: Global placement
        self._global_placement(gates, nets)
        
        # Phase 2: Legalization
        self._legalize_placement()
        
        return self.placed_gates
    
    def _global_placement(self, gates: Dict[str, Gate], nets: Dict[str, Net]):
        """Analytical placement using center-of-gravity method"""
        # Initialize with random positions
        for gate_name, gate in gates.items():
            x = random.uniform(0, self.chip_width - gate.width)
            y = random.uniform(0, self.chip_height - gate.height)
            self.placed_gates[gate_name] = PlacedGate(gate, x, y, False)
        
        # Iterative improvement using force-directed method
        for iteration in range(50):
            forces = self._calculate_forces(nets)
            self._update_positions(forces, learning_rate=0.1)
    
    def _calculate_forces(self, nets: Dict[str, Net]) -> Dict[str, Tuple[float, float]]:
        """Calculate forces on each gate due to net connections"""
        forces = {name: (0.0, 0.0) for name in self.placed_gates.keys()}
        
        for net_name, net in nets.items():
            # Get all gates connected to this net
            connected_gates = []
            for connection in net.connections:
                gate_name = connection.split('.')[0]
                if gate_name in self.placed_gates:
                    connected_gates.append(gate_name)
            
            if len(connected_gates) < 2:
                continue
            
            # Calculate center of gravity for this net
            cx = sum(self.placed_gates[g].x for g in connected_gates) / len(connected_gates)
            cy = sum(self.placed_gates[g].y for g in connected_gates) / len(connected_gates)
            
            # Apply attractive force towards center
            for gate_name in connected_gates:
                gate_pos = self.placed_gates[gate_name]
                dx = cx - gate_pos.x
                dy = cy - gate_pos.y
                
                # Force proportional to distance
                force_x = dx * 0.1
                force_y = dy * 0.1
                
                current_fx, current_fy = forces[gate_name]
                forces[gate_name] = (current_fx + force_x, current_fy + force_y)
        
        return forces
    
    def _update_positions(self, forces: Dict[str, Tuple[float, float]], learning_rate: float):
        """Update gate positions based on forces"""
        for gate_name, (fx, fy) in forces.items():
            placed_gate = self.placed_gates[gate_name]
            
            # Update position
            new_x = placed_gate.x + fx * learning_rate
            new_y = placed_gate.y + fy * learning_rate
            
            # Keep within chip boundaries
            new_x = max(0, min(new_x, self.chip_width - placed_gate.gate.width))
            new_y = max(0, min(new_y, self.chip_height - placed_gate.gate.height))
            
            placed_gate.x = new_x
            placed_gate.y = new_y
    
    def _legalize_placement(self):
        """Snap gates to legal placement sites"""
        for gate_name, placed_gate in self.placed_gates.items():
            legal_site = self._find_nearest_legal_site(placed_gate.x, placed_gate.y)
            if legal_site:
                placed_gate.x = legal_site.x
                placed_gate.y = legal_site.y
                placed_gate.placed = True
                legal_site.occupied = True
    
    def _find_nearest_legal_site(self, x: float, y: float) -> PlacementSite:
        """Find the nearest unoccupied placement site"""
        best_site = None
        best_distance = float('inf')
        
        for row in self.placement_sites:
            for site in row:
                if not site.occupied:
                    distance = math.sqrt((site.x - x)**2 + (site.y - y)**2)
                    if distance < best_distance:
                        best_distance = distance
                        best_site = site
        
        return best_site
    
    def get_placement_quality(self, nets: Dict[str, Net]) -> float:
        """Calculate total wirelength as placement quality metric"""
        total_wirelength = 0.0
        
        for net_name, net in nets.items():
            connected_gates = []
            for connection in net.connections:
                gate_name = connection.split('.')[0]
                if gate_name in self.placed_gates:
                    placed_gate = self.placed_gates[gate_name]
                    connected_gates.append((placed_gate.x, placed_gate.y))
            
            if len(connected_gates) >= 2:
                # Calculate bounding box wirelength
                min_x = min(pos[0] for pos in connected_gates)
                max_x = max(pos[0] for pos in connected_gates)
                min_y = min(pos[1] for pos in connected_gates)
                max_y = max(pos[1] for pos in connected_gates)
                
                wirelength = (max_x - min_x) + (max_y - min_y)
                total_wirelength += wirelength
        
        return total_wirelength