#!/usr/bin/env python3
"""
Transistor-Level Placement Algorithm
Handles CMOS complementary pair placement and power rail alignment
"""

import math
import random
from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
from transistor_library import TransistorInstance, CellLayout, PowerRail

@dataclass
class PlacementConstraint:
    """Placement constraint for transistor pairs"""
    constraint_type: str  # 'complementary_pair', 'power_alignment', 'signal_flow'
    transistors: List[str]  # transistor names involved
    parameters: Dict = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}

class TransistorPlacer:
    """Advanced transistor-level placement engine"""
    
    def __init__(self, cell_height: float = 2.5):
        self.cell_height = cell_height
        self.constraints: List[PlacementConstraint] = []
        self.transistor_pairs: List[Tuple[str, str]] = []  # (pmos, nmos) pairs
        self.placement_grid = 0.05  # 50nm grid
        
    def place_transistors(self, transistors: List[TransistorInstance], nets: Set[str]) -> CellLayout:
        """Main transistor placement algorithm"""
        
        # Create cell layout
        cell = CellLayout("transistor_cell", self.cell_height)
        
        # Analyze circuit topology
        self._analyze_circuit_topology(transistors, nets)
        
        # Generate placement constraints
        self._generate_placement_constraints(transistors)
        
        # Perform initial placement
        self._initial_placement(transistors, cell)
        
        # Optimize placement
        self._optimize_placement(transistors, cell, nets)
        
        # Add transistors to cell
        for transistor in transistors:
            cell.add_transistor(transistor)
        
        return cell
    
    def _analyze_circuit_topology(self, transistors: List[TransistorInstance], nets: Set[str]):
        """Analyze circuit to identify complementary pairs and signal flow"""
        
        # Group transistors by type
        nmos_transistors = {t.name: t for t in transistors if t.model.type == 'nmos'}
        pmos_transistors = {t.name: t for t in transistors if t.model.type == 'pmos'}
        
        # Find complementary pairs (same gate and output)
        self.transistor_pairs = []
        
        for nmos_name, nmos in nmos_transistors.items():
            for pmos_name, pmos in pmos_transistors.items():
                # Check if they form a complementary pair
                if (nmos.connections.get('gate') == pmos.connections.get('gate') and
                    nmos.connections.get('drain') == pmos.connections.get('drain')):
                    self.transistor_pairs.append((pmos_name, nmos_name))
        
        print(f"Found {len(self.transistor_pairs)} complementary transistor pairs")
    
    def _generate_placement_constraints(self, transistors: List[TransistorInstance]):
        """Generate placement constraints based on circuit analysis"""
        
        self.constraints = []
        
        # Add complementary pair constraints
        for pmos_name, nmos_name in self.transistor_pairs:
            constraint = PlacementConstraint(
                constraint_type='complementary_pair',
                transistors=[pmos_name, nmos_name],
                parameters={'vertical_alignment': True, 'max_separation': 2.0}
            )
            self.constraints.append(constraint)
        
        # Add power rail alignment constraints
        for transistor in transistors:
            if transistor.model.type == 'pmos':
                constraint = PlacementConstraint(
                    constraint_type='power_alignment',
                    transistors=[transistor.name],
                    parameters={'rail': 'VDD', 'preferred_y': self.cell_height * 0.75}
                )
                self.constraints.append(constraint)
            else:  # nmos
                constraint = PlacementConstraint(
                    constraint_type='power_alignment',
                    transistors=[transistor.name],
                    parameters={'rail': 'VSS', 'preferred_y': self.cell_height * 0.25}
                )
                self.constraints.append(constraint)
    
    def _initial_placement(self, transistors: List[TransistorInstance], cell: CellLayout):
        """Perform initial placement based on constraints"""
        
        transistor_dict = {t.name: t for t in transistors}
        placed_transistors = set()
        
        current_x = 1.0  # Start position
        
        # Place complementary pairs first
        for pmos_name, nmos_name in self.transistor_pairs:
            if pmos_name in placed_transistors or nmos_name in placed_transistors:
                continue
                
            pmos = transistor_dict[pmos_name]
            nmos = transistor_dict[nmos_name]
            
            # Place PMOS in upper half
            pmos.x = current_x
            pmos.y = self.cell_height * 0.75
            
            # Place NMOS in lower half, aligned vertically
            nmos.x = current_x
            nmos.y = self.cell_height * 0.25
            
            placed_transistors.add(pmos_name)
            placed_transistors.add(nmos_name)
            
            # Calculate spacing based on transistor width
            spacing = max(pmos.model.get_physical_dimensions()[0], 
                         nmos.model.get_physical_dimensions()[0]) + 0.5
            current_x += spacing
        
        # Place remaining transistors
        for transistor in transistors:
            if transistor.name in placed_transistors:
                continue
                
            transistor.x = current_x
            if transistor.model.type == 'pmos':
                transistor.y = self.cell_height * 0.75
            else:
                transistor.y = self.cell_height * 0.25
            
            spacing = transistor.model.get_physical_dimensions()[0] + 0.5
            current_x += spacing
    
    def _optimize_placement(self, transistors: List[TransistorInstance], cell: CellLayout, nets: Set[str]):
        """Optimize placement using simulated annealing"""
        
        # Calculate initial cost
        current_cost = self._calculate_placement_cost(transistors, nets)
        best_cost = current_cost
        best_positions = [(t.x, t.y) for t in transistors]
        
        # Simulated annealing parameters
        initial_temp = 100.0
        final_temp = 1.0
        cooling_rate = 0.95
        max_iterations = 1000
        
        temperature = initial_temp
        
        for iteration in range(max_iterations):
            # Generate neighbor solution
            self._generate_neighbor_placement(transistors)
            
            # Calculate new cost
            new_cost = self._calculate_placement_cost(transistors, nets)
            
            # Accept or reject the move
            if (new_cost < current_cost or 
                random.random() < math.exp(-(new_cost - current_cost) / temperature)):
                current_cost = new_cost
                
                # Update best solution
                if new_cost < best_cost:
                    best_cost = new_cost
                    best_positions = [(t.x, t.y) for t in transistors]
            else:
                # Reject the move - restore previous positions
                self._restore_positions(transistors, [(t.x, t.y) for t in transistors])
            
            # Cool down
            temperature *= cooling_rate
            
            if iteration % 100 == 0:
                print(f"Optimization iteration {iteration}: cost = {current_cost:.3f}, temp = {temperature:.3f}")
        
        # Apply best solution
        for i, transistor in enumerate(transistors):
            transistor.x, transistor.y = best_positions[i]
        
        print(f"Final placement cost: {best_cost:.3f}")
    
    def _calculate_placement_cost(self, transistors: List[TransistorInstance], nets: Set[str]) -> float:
        """Calculate placement cost function"""
        
        total_cost = 0.0
        
        # Wirelength cost
        wirelength_cost = self._calculate_wirelength_cost(transistors, nets)
        total_cost += wirelength_cost * 1.0
        
        # Constraint violation cost
        constraint_cost = self._calculate_constraint_cost(transistors)
        total_cost += constraint_cost * 10.0  # Heavy penalty for constraint violations
        
        # Power rail distance cost
        power_cost = self._calculate_power_rail_cost(transistors)
        total_cost += power_cost * 2.0
        
        return total_cost
    
    def _calculate_wirelength_cost(self, transistors: List[TransistorInstance], nets: Set[str]) -> float:
        """Calculate total wirelength cost"""
        
        # Build net connectivity
        net_terminals = {}
        for transistor in transistors:
            for terminal, net_name in transistor.connections.items():
                if net_name not in net_terminals:
                    net_terminals[net_name] = []
                
                terminal_pos = transistor.get_terminal_positions()[terminal]
                net_terminals[net_name].append(terminal_pos)
        
        # Calculate half-perimeter wirelength for each net
        total_wirelength = 0.0
        for net_name, positions in net_terminals.items():
            if len(positions) < 2:
                continue
                
            x_coords = [pos[0] for pos in positions]
            y_coords = [pos[1] for pos in positions]
            
            hpwl = (max(x_coords) - min(x_coords)) + (max(y_coords) - min(y_coords))
            total_wirelength += hpwl
        
        return total_wirelength
    
    def _calculate_constraint_cost(self, transistors: List[TransistorInstance]) -> float:
        """Calculate constraint violation cost"""
        
        transistor_dict = {t.name: t for t in transistors}
        violation_cost = 0.0
        
        for constraint in self.constraints:
            if constraint.constraint_type == 'complementary_pair':
                pmos_name, nmos_name = constraint.transistors
                if pmos_name in transistor_dict and nmos_name in transistor_dict:
                    pmos = transistor_dict[pmos_name]
                    nmos = transistor_dict[nmos_name]
                    
                    # Check vertical alignment
                    x_diff = abs(pmos.x - nmos.x)
                    if x_diff > 0.1:  # 100nm tolerance
                        violation_cost += x_diff * 10.0
                    
                    # Check maximum separation
                    max_sep = constraint.parameters.get('max_separation', 2.0)
                    y_diff = abs(pmos.y - nmos.y)
                    if y_diff > max_sep:
                        violation_cost += (y_diff - max_sep) * 5.0
            
            elif constraint.constraint_type == 'power_alignment':
                transistor_name = constraint.transistors[0]
                if transistor_name in transistor_dict:
                    transistor = transistor_dict[transistor_name]
                    preferred_y = constraint.parameters.get('preferred_y', 1.0)
                    y_diff = abs(transistor.y - preferred_y)
                    violation_cost += y_diff * 2.0
        
        return violation_cost
    
    def _calculate_power_rail_cost(self, transistors: List[TransistorInstance]) -> float:
        """Calculate cost based on distance to power rails"""
        
        vdd_y = self.cell_height - 0.25
        vss_y = 0.25
        
        power_cost = 0.0
        
        for transistor in transistors:
            if transistor.model.type == 'pmos':
                # PMOS should be close to VDD rail
                bulk_pos = transistor.get_terminal_positions()['bulk']
                distance_to_vdd = abs(bulk_pos[1] - vdd_y)
                power_cost += distance_to_vdd
            else:
                # NMOS should be close to VSS rail
                bulk_pos = transistor.get_terminal_positions()['bulk']
                distance_to_vss = abs(bulk_pos[1] - vss_y)
                power_cost += distance_to_vss
        
        return power_cost
    
    def _generate_neighbor_placement(self, transistors: List[TransistorInstance]):
        """Generate neighbor solution by perturbing current placement"""
        
        # Select random transistor to move
        transistor = random.choice(transistors)
        
        # Store original position
        orig_x, orig_y = transistor.x, transistor.y
        
        # Generate small random perturbation
        dx = random.uniform(-0.2, 0.2)
        dy = random.uniform(-0.1, 0.1)
        
        # Apply perturbation with bounds checking
        transistor.x = max(0.5, transistor.x + dx)
        transistor.y = max(0.2, min(self.cell_height - 0.2, transistor.y + dy))
        
        # Snap to placement grid
        transistor.x = round(transistor.x / self.placement_grid) * self.placement_grid
        transistor.y = round(transistor.y / self.placement_grid) * self.placement_grid
    
    def _restore_positions(self, transistors: List[TransistorInstance], positions: List[Tuple[float, float]]):
        """Restore transistor positions"""
        for i, transistor in enumerate(transistors):
            transistor.x, transistor.y = positions[i]

if __name__ == "__main__":
    # Test transistor placer
    from transistor_library import TransistorLibrary
    
    lib = TransistorLibrary()
    
    # Create test transistors (CMOS inverter)
    transistors = [
        TransistorInstance('MP1', lib.get_model('pmos_std'), 
                          {'gate': 'A', 'source': 'VDD', 'drain': 'Y', 'bulk': 'VDD'}),
        TransistorInstance('MN1', lib.get_model('nmos_std'),
                          {'gate': 'A', 'source': 'VSS', 'drain': 'Y', 'bulk': 'VSS'})
    ]
    
    nets = {'A', 'Y', 'VDD', 'VSS'}
    
    placer = TransistorPlacer()
    cell_layout = placer.place_transistors(transistors, nets)
    
    print(f"\nPlacement results:")
    print(f"Cell dimensions: {cell_layout.get_cell_width():.2f} × {cell_layout.height:.2f} μm")
    
    for transistor in cell_layout.transistors:
        print(f"{transistor.name}: ({transistor.x:.3f}, {transistor.y:.3f}) μm")
        terminals = transistor.get_terminal_positions()
        for terminal, pos in terminals.items():
            print(f"  {terminal}: ({pos[0]:.3f}, {pos[1]:.3f})")
    
    print("✅ Transistor placement test complete!")