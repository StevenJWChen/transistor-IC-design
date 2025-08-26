"""
Optimized Placement Algorithm
Implements advanced placement techniques for minimal wirelength and area
"""

import math
import random
import numpy as np
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass
from netlist_parser import Gate, Net

@dataclass
class OptimizedPlacedGate:
    gate: Gate
    x: float
    y: float
    placed: bool = False
    cluster_id: int = -1

@dataclass
class ClusterInfo:
    gates: List[str]
    center_x: float
    center_y: float
    connections: int

class OptimizedPlacer:
    def __init__(self, target_utilization: float = 0.8):
        self.target_utilization = target_utilization
        self.placed_gates: Dict[str, OptimizedPlacedGate] = {}
        self.clusters: Dict[int, ClusterInfo] = {}
        self.connectivity_matrix: Dict[Tuple[str, str], float] = {}
        
    def optimize_placement(self, gates: Dict[str, Gate], nets: Dict[str, Net]) -> Tuple[Dict[str, OptimizedPlacedGate], float, float]:
        """
        Main optimization flow:
        1. Connectivity analysis and clustering
        2. Area estimation and chip sizing
        3. Simulated annealing placement
        4. Final optimization
        """
        # Step 1: Analyze connectivity and create clusters
        self._analyze_connectivity(gates, nets)
        self._create_clusters(gates, nets)
        
        # Step 2: Estimate optimal chip area
        chip_width, chip_height = self._estimate_optimal_area(gates)
        
        # Step 3: Initial placement with clustering
        self._cluster_aware_placement(gates, nets, chip_width, chip_height)
        
        # Step 4: Simulated annealing optimization
        best_placement = self._simulated_annealing_optimization(nets, chip_width, chip_height)
        
        # Step 5: Final local optimization
        final_wirelength = self._local_optimization(nets)
        
        actual_area = chip_width * chip_height
        
        return best_placement, final_wirelength, actual_area
    
    def _analyze_connectivity(self, gates: Dict[str, Gate], nets: Dict[str, Net]):
        """Analyze connectivity between gates to guide placement"""
        # Build connectivity matrix
        for net_name, net in nets.items():
            # Get all gates connected to this net
            connected_gates = []
            for connection in net.connections:
                gate_name = connection.split('.')[0]
                if gate_name in gates:
                    connected_gates.append(gate_name)
            
            # Add connectivity weight between all pairs
            weight = 1.0 / max(1, len(connected_gates) - 1)  # Higher weight for fewer connections
            
            for i in range(len(connected_gates)):
                for j in range(i + 1, len(connected_gates)):
                    gate1, gate2 = connected_gates[i], connected_gates[j]
                    key = (min(gate1, gate2), max(gate1, gate2))
                    self.connectivity_matrix[key] = self.connectivity_matrix.get(key, 0) + weight
    
    def _create_clusters(self, gates: Dict[str, Gate], nets: Dict[str, Net]):
        """Create clusters of highly connected gates"""
        # Simple clustering based on connectivity strength
        unassigned_gates = set(gates.keys())
        cluster_id = 0
        
        while unassigned_gates:
            # Start new cluster with highest connectivity gate
            seed_gate = max(unassigned_gates, 
                          key=lambda g: sum(self.connectivity_matrix.get((min(g, other), max(g, other)), 0)
                                          for other in unassigned_gates if other != g))
            
            cluster_gates = [seed_gate]
            unassigned_gates.remove(seed_gate)
            
            # Add strongly connected gates to cluster
            while True:
                best_gate = None
                best_connectivity = 0.3  # Minimum threshold
                
                for candidate in unassigned_gates:
                    connectivity = sum(self.connectivity_matrix.get((min(candidate, g), max(candidate, g)), 0)
                                     for g in cluster_gates)
                    if connectivity > best_connectivity:
                        best_connectivity = connectivity
                        best_gate = candidate
                
                if best_gate:
                    cluster_gates.append(best_gate)
                    unassigned_gates.remove(best_gate)
                else:
                    break
            
            # Create cluster info
            self.clusters[cluster_id] = ClusterInfo(
                gates=cluster_gates,
                center_x=0, center_y=0,  # Will be calculated later
                connections=len(cluster_gates)
            )
            cluster_id += 1
    
    def _estimate_optimal_area(self, gates: Dict[str, Gate]) -> Tuple[float, float]:
        """Estimate optimal chip dimensions for minimal area"""
        total_gate_area = sum(gate.width * gate.height for gate in gates.values())
        
        # Target utilization to allow for routing
        target_area = total_gate_area / self.target_utilization
        
        # Prefer square-ish aspect ratio for minimal wirelength
        side_length = math.sqrt(target_area)
        
        # Ensure minimum dimensions and round up
        min_dimension = math.sqrt(total_gate_area) * 1.2  # Minimum spacing
        chip_width = max(side_length, min_dimension)
        chip_height = max(side_length, min_dimension)
        
        # Round to nice numbers
        chip_width = math.ceil(chip_width / 5) * 5
        chip_height = math.ceil(chip_height / 5) * 5
        
        return chip_width, chip_height
    
    def _cluster_aware_placement(self, gates: Dict[str, Gate], nets: Dict[str, Net], 
                               chip_width: float, chip_height: float):
        """Initial placement that keeps clusters together"""
        
        # Determine cluster positions using force-directed approach
        cluster_positions = {}
        
        if len(self.clusters) == 1:
            # Single cluster - place at center
            cluster_id = list(self.clusters.keys())[0]
            cluster_positions[cluster_id] = (chip_width/2, chip_height/2)
        else:
            # Multiple clusters - distribute based on inter-cluster connectivity
            # Start with regular grid positions
            grid_size = math.ceil(math.sqrt(len(self.clusters)))
            
            for i, cluster_id in enumerate(self.clusters.keys()):
                row = i // grid_size
                col = i % grid_size
                x = (col + 0.5) * chip_width / grid_size
                y = (row + 0.5) * chip_height / grid_size
                cluster_positions[cluster_id] = (x, y)
        
        # Place gates within clusters
        for cluster_id, cluster_info in self.clusters.items():
            center_x, center_y = cluster_positions[cluster_id]
            
            # Calculate cluster area
            cluster_gates = cluster_info.gates
            cluster_gate_area = sum(gates[g].width * gates[g].height for g in cluster_gates)
            cluster_radius = math.sqrt(cluster_gate_area / math.pi) * 1.5  # Add spacing
            
            # Place gates in cluster using spiral pattern
            for i, gate_name in enumerate(cluster_gates):
                if i == 0:
                    x, y = center_x, center_y
                else:
                    # Spiral placement
                    angle = 2 * math.pi * i / len(cluster_gates)
                    radius = cluster_radius * math.sqrt(i / len(cluster_gates))
                    x = center_x + radius * math.cos(angle)
                    y = center_y + radius * math.sin(angle)
                
                # Ensure within chip boundaries
                gate_width = gates[gate_name].width
                gate_height = gates[gate_name].height
                x = max(gate_width/2, min(x, chip_width - gate_width/2))
                y = max(gate_height/2, min(y, chip_height - gate_height/2))
                
                self.placed_gates[gate_name] = OptimizedPlacedGate(
                    gate=gates[gate_name], x=x, y=y, placed=True, cluster_id=cluster_id
                )
    
    def _simulated_annealing_optimization(self, nets: Dict[str, Net], 
                                        chip_width: float, chip_height: float) -> Dict[str, OptimizedPlacedGate]:
        """Optimize placement using simulated annealing"""
        
        current_cost = self._calculate_total_wirelength(nets)
        best_cost = current_cost
        best_placement = {name: OptimizedPlacedGate(pg.gate, pg.x, pg.y, pg.placed, pg.cluster_id) 
                         for name, pg in self.placed_gates.items()}
        
        # Annealing parameters
        initial_temp = current_cost * 0.1
        final_temp = current_cost * 0.001
        max_iterations = 2000
        
        temp = initial_temp
        cooling_rate = math.pow(final_temp / initial_temp, 1.0 / max_iterations)
        
        for iteration in range(max_iterations):
            # Generate neighbor solution
            self._generate_neighbor_solution(chip_width, chip_height)
            
            new_cost = self._calculate_total_wirelength(nets)
            delta_cost = new_cost - current_cost
            
            # Accept or reject the move
            if delta_cost < 0 or random.random() < math.exp(-delta_cost / temp):
                current_cost = new_cost
                
                # Update best solution
                if new_cost < best_cost:
                    best_cost = new_cost
                    best_placement = {name: OptimizedPlacedGate(pg.gate, pg.x, pg.y, pg.placed, pg.cluster_id) 
                                    for name, pg in self.placed_gates.items()}
            else:
                # Reject move - restore previous positions
                self._restore_previous_positions()
            
            # Cool down
            temp *= cooling_rate
            
            # Progress reporting
            if iteration % 200 == 0:
                improvement = (initial_temp - best_cost) / initial_temp * 100
                print(f"  Iteration {iteration}: Cost={best_cost:.1f}, Improvement={improvement:.1f}%")
        
        # Restore best solution
        self.placed_gates = best_placement
        return best_placement
    
    def _generate_neighbor_solution(self, chip_width: float, chip_height: float):
        """Generate a neighbor solution by moving or swapping gates"""
        self.previous_positions = {name: (pg.x, pg.y) for name, pg in self.placed_gates.items()}
        
        if random.random() < 0.7:  # 70% chance to move a gate
            # Move a random gate
            gate_name = random.choice(list(self.placed_gates.keys()))
            placed_gate = self.placed_gates[gate_name]
            
            # Calculate move distance based on cluster membership
            max_move = min(chip_width, chip_height) * 0.1  # 10% of chip dimension
            
            dx = random.uniform(-max_move, max_move)
            dy = random.uniform(-max_move, max_move)
            
            new_x = placed_gate.x + dx
            new_y = placed_gate.y + dy
            
            # Ensure within boundaries
            gate_width = placed_gate.gate.width
            gate_height = placed_gate.gate.height
            new_x = max(gate_width/2, min(new_x, chip_width - gate_width/2))
            new_y = max(gate_height/2, min(new_y, chip_height - gate_height/2))
            
            placed_gate.x = new_x
            placed_gate.y = new_y
        
        else:  # 30% chance to swap two gates
            # Swap positions of two gates
            gate_names = random.sample(list(self.placed_gates.keys()), 2)
            gate1, gate2 = self.placed_gates[gate_names[0]], self.placed_gates[gate_names[1]]
            
            gate1.x, gate2.x = gate2.x, gate1.x
            gate1.y, gate2.y = gate2.y, gate1.y
    
    def _restore_previous_positions(self):
        """Restore previous gate positions"""
        for name, (x, y) in self.previous_positions.items():
            self.placed_gates[name].x = x
            self.placed_gates[name].y = y
    
    def _local_optimization(self, nets: Dict[str, Net]) -> float:
        """Final local optimization using gradient descent"""
        learning_rate = 0.1
        max_iterations = 100
        
        for iteration in range(max_iterations):
            gradients = self._calculate_wirelength_gradients(nets)
            
            # Update positions
            total_movement = 0
            for gate_name, (grad_x, grad_y) in gradients.items():
                placed_gate = self.placed_gates[gate_name]
                
                # Update with momentum
                move_x = -learning_rate * grad_x
                move_y = -learning_rate * grad_y
                
                placed_gate.x += move_x
                placed_gate.y += move_y
                
                total_movement += abs(move_x) + abs(move_y)
            
            # Early termination if converged
            if total_movement < 0.1:
                break
            
            # Decay learning rate
            learning_rate *= 0.95
        
        return self._calculate_total_wirelength(nets)
    
    def _calculate_wirelength_gradients(self, nets: Dict[str, Net]) -> Dict[str, Tuple[float, float]]:
        """Calculate gradients of wirelength with respect to gate positions"""
        gradients = {name: (0.0, 0.0) for name in self.placed_gates.keys()}
        
        for net_name, net in nets.items():
            # Get connected gates
            connected_gates = []
            for connection in net.connections:
                gate_name = connection.split('.')[0]
                if gate_name in self.placed_gates:
                    connected_gates.append(gate_name)
            
            if len(connected_gates) < 2:
                continue
            
            # Calculate gradients using Half-Perimeter Wire Length (HPWL) model
            gate_positions = [(self.placed_gates[g].x, self.placed_gates[g].y) for g in connected_gates]
            
            min_x = min(pos[0] for pos in gate_positions)
            max_x = max(pos[0] for pos in gate_positions)
            min_y = min(pos[1] for pos in gate_positions)
            max_y = max(pos[1] for pos in gate_positions)
            
            for gate_name in connected_gates:
                gate_x, gate_y = self.placed_gates[gate_name].x, self.placed_gates[gate_name].y
                current_grad_x, current_grad_y = gradients[gate_name]
                
                # Gradient calculation for HPWL
                grad_x = 1.0 if gate_x == max_x else (-1.0 if gate_x == min_x else 0.0)
                grad_y = 1.0 if gate_y == max_y else (-1.0 if gate_y == min_y else 0.0)
                
                gradients[gate_name] = (current_grad_x + grad_x, current_grad_y + grad_y)
        
        return gradients
    
    def _calculate_total_wirelength(self, nets: Dict[str, Net]) -> float:
        """Calculate total half-perimeter wirelength"""
        total_wirelength = 0.0
        
        for net_name, net in nets.items():
            connected_gates = []
            for connection in net.connections:
                gate_name = connection.split('.')[0]
                if gate_name in self.placed_gates:
                    placed_gate = self.placed_gates[gate_name]
                    connected_gates.append((placed_gate.x, placed_gate.y))
            
            if len(connected_gates) >= 2:
                # Half-perimeter wirelength
                min_x = min(pos[0] for pos in connected_gates)
                max_x = max(pos[0] for pos in connected_gates)
                min_y = min(pos[1] for pos in connected_gates)
                max_y = max(pos[1] for pos in connected_gates)
                
                wirelength = (max_x - min_x) + (max_y - min_y)
                total_wirelength += wirelength
        
        return total_wirelength
    
    def get_optimization_report(self) -> str:
        """Generate optimization report"""
        report = []
        report.append("=== OPTIMIZATION REPORT ===")
        report.append(f"Total Gates Placed: {len(self.placed_gates)}")
        report.append(f"Number of Clusters: {len(self.clusters)}")
        report.append(f"Target Utilization: {self.target_utilization:.1%}")
        
        # Cluster analysis
        report.append("\nCluster Analysis:")
        for cluster_id, cluster_info in self.clusters.items():
            report.append(f"  Cluster {cluster_id}: {len(cluster_info.gates)} gates")
            gate_types = {}
            for gate_name in cluster_info.gates:
                gate_type = self.placed_gates[gate_name].gate.gate_type
                gate_types[gate_type] = gate_types.get(gate_type, 0) + 1
            for gate_type, count in gate_types.items():
                report.append(f"    {gate_type}: {count}")
        
        return "\n".join(report)