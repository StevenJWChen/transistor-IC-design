#!/usr/bin/env python3
"""
Transistor-Level Router with Power Rails and Multi-Layer Support
Handles detailed routing for MOSFET terminals and power connections
"""

import heapq
import math
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from transistor_library import TransistorInstance, CellLayout, PowerRail

@dataclass
class RoutingPoint:
    """3D routing point with layer information"""
    x: float
    y: float
    layer: str  # 'poly', 'metal1', 'metal2', etc.
    
    def __hash__(self):
        return hash((self.x, self.y, self.layer))
    
    def __eq__(self, other):
        return (self.x, self.y, self.layer) == (other.x, other.y, other.layer)
    
    def __lt__(self, other):
        return (self.x, self.y, self.layer) < (other.x, other.y, other.layer)

@dataclass
class RoutingSegment:
    """Represents a routed segment"""
    start: RoutingPoint
    end: RoutingPoint
    net_name: str
    width: float = 0.1  # Default wire width
    
    def length(self) -> float:
        return math.sqrt((self.end.x - self.start.x)**2 + (self.end.y - self.start.y)**2)

@dataclass
class Via:
    """Represents a via between layers"""
    x: float
    y: float
    bottom_layer: str
    top_layer: str
    net_name: str

class TransistorRouter:
    """Advanced transistor-level routing engine"""
    
    def __init__(self, cell_layout: CellLayout):
        self.cell_layout = cell_layout
        self.routing_grid = 0.05  # 50nm routing grid
        self.layers = ['poly', 'metal1', 'metal2', 'metal3']
        self.layer_directions = {
            'poly': 'both',      # Polysilicon can route in any direction
            'metal1': 'horizontal',  # Metal1 preferred horizontal
            'metal2': 'vertical',    # Metal2 preferred vertical  
            'metal3': 'horizontal'   # Metal3 preferred horizontal
        }
        
        # Routing costs per layer
        self.layer_costs = {
            'poly': 1.5,     # Higher cost due to resistance
            'metal1': 1.0,   # Base cost
            'metal2': 1.2,   # Slightly higher for upper metal
            'metal3': 1.5    # Highest cost for top metal
        }
        
        # Via costs between layers
        self.via_costs = {
            ('poly', 'metal1'): 5.0,
            ('metal1', 'metal2'): 3.0,
            ('metal2', 'metal3'): 4.0
        }
        
        self.routed_segments: List[RoutingSegment] = []
        self.vias: List[Via] = []
        self.obstacles: Set[Tuple[float, float, str]] = set()
        
    def route_all_nets(self, transistors: List[TransistorInstance]) -> Dict:
        """Route all nets in the transistor layout"""
        
        # Build net connectivity
        net_terminals = self._build_net_connectivity(transistors)
        
        # Route power rails first
        self._route_power_rails(net_terminals)
        
        # Route signal nets
        signal_nets = {net: terminals for net, terminals in net_terminals.items() 
                      if not self._is_power_net(net)}
        
        routing_success = 0
        total_wirelength = 0.0
        
        # Sort nets by complexity (number of terminals)
        sorted_nets = sorted(signal_nets.items(), key=lambda x: len(x[1]))
        
        for net_name, terminals in sorted_nets:
            print(f"Routing net '{net_name}' with {len(terminals)} terminals...")
            
            if len(terminals) < 2:
                continue
                
            success, wirelength = self._route_multi_terminal_net(net_name, terminals)
            
            if success:
                routing_success += 1
                total_wirelength += wirelength
            else:
                print(f"  Failed to route net '{net_name}'")
        
        # Calculate routing statistics
        total_nets = len(signal_nets)
        success_rate = (routing_success / total_nets * 100) if total_nets > 0 else 100
        
        return {
            'success_rate': success_rate,
            'total_wirelength': total_wirelength,
            'routed_segments': self.routed_segments,
            'vias': self.vias,
            'net_count': total_nets
        }
    
    def _build_net_connectivity(self, transistors: List[TransistorInstance]) -> Dict[str, List[Tuple[float, float, str]]]:
        """Build connectivity map for all nets"""
        
        net_terminals = {}
        
        for transistor in transistors:
            terminal_positions = transistor.get_terminal_positions()
            
            for terminal_name, net_name in transistor.connections.items():
                if net_name not in net_terminals:
                    net_terminals[net_name] = []
                
                pos = terminal_positions[terminal_name]
                
                # Determine the appropriate layer for each terminal
                if terminal_name == 'gate':
                    layer = 'poly'  # Gate connections use polysilicon
                else:
                    layer = 'metal1'  # Source/drain/bulk use metal1
                
                net_terminals[net_name].append((pos[0], pos[1], layer))
        
        return net_terminals
    
    def _is_power_net(self, net_name: str) -> bool:
        """Check if a net is a power or ground net"""
        power_names = ['vdd', 'vcc', 'vpwr', 'vss', 'gnd', 'ground', 'gndr']
        return net_name.lower() in power_names
    
    def _route_power_rails(self, net_terminals: Dict[str, List[Tuple[float, float, str]]]):
        """Route power and ground rails"""
        
        cell_width = self.cell_layout.get_cell_width()
        
        # Route VDD rail (top)
        vdd_nets = [net for net in net_terminals.keys() if net.lower() in ['vdd', 'vcc', 'vpwr']]
        for vdd_net in vdd_nets:
            rail_y = self.cell_layout.height - 0.25
            rail_segment = RoutingSegment(
                start=RoutingPoint(0.0, rail_y, 'metal1'),
                end=RoutingPoint(cell_width, rail_y, 'metal1'),
                net_name=vdd_net,
                width=0.3  # Wide power rail
            )
            self.routed_segments.append(rail_segment)
            
            # Connect PMOS bulk terminals to VDD rail
            self._connect_to_power_rail(net_terminals, vdd_net, rail_y, 'metal1')
        
        # Route VSS rail (bottom)  
        vss_nets = [net for net in net_terminals.keys() if net.lower() in ['vss', 'gnd', 'ground', 'gndr']]
        for vss_net in vss_nets:
            rail_y = 0.25
            rail_segment = RoutingSegment(
                start=RoutingPoint(0.0, rail_y, 'metal1'),
                end=RoutingPoint(cell_width, rail_y, 'metal1'),
                net_name=vss_net,
                width=0.3  # Wide power rail
            )
            self.routed_segments.append(rail_segment)
            
            # Connect NMOS bulk terminals to VSS rail
            self._connect_to_power_rail(net_terminals, vss_net, rail_y, 'metal1')
    
    def _connect_to_power_rail(self, net_terminals: Dict, net_name: str, rail_y: float, rail_layer: str):
        """Connect terminals to power rail"""
        
        if net_name not in net_terminals:
            return
            
        for x, y, layer in net_terminals[net_name]:
            # Create vertical connection to rail
            if layer != rail_layer:
                # Add via if different layers
                via = Via(x, y, layer, rail_layer, net_name)
                self.vias.append(via)
            
            # Connect to rail
            connection = RoutingSegment(
                start=RoutingPoint(x, y, layer),
                end=RoutingPoint(x, rail_y, rail_layer),
                net_name=net_name,
                width=0.1
            )
            self.routed_segments.append(connection)
    
    def _route_multi_terminal_net(self, net_name: str, terminals: List[Tuple[float, float, str]]) -> Tuple[bool, float]:
        """Route a multi-terminal net using minimum spanning tree approach"""
        
        if len(terminals) < 2:
            return True, 0.0
        
        # Convert terminals to routing points
        routing_points = [RoutingPoint(x, y, layer) for x, y, layer in terminals]
        
        # Build minimum spanning tree
        mst_edges = self._build_minimum_spanning_tree(routing_points)
        
        total_wirelength = 0.0
        all_routed = True
        
        # Route each edge in the MST
        for start_point, end_point in mst_edges:
            success, wirelength = self._route_point_to_point(net_name, start_point, end_point)
            
            if success:
                total_wirelength += wirelength
            else:
                all_routed = False
        
        return all_routed, total_wirelength
    
    def _build_minimum_spanning_tree(self, points: List[RoutingPoint]) -> List[Tuple[RoutingPoint, RoutingPoint]]:
        """Build minimum spanning tree for routing points"""
        
        if len(points) <= 1:
            return []
        
        # Use Prim's algorithm
        mst_edges = []
        visited = {points[0]}
        
        while len(visited) < len(points):
            min_edge = None
            min_cost = float('inf')
            
            for visited_point in visited:
                for unvisited_point in points:
                    if unvisited_point in visited:
                        continue
                    
                    cost = self._calculate_routing_cost(visited_point, unvisited_point)
                    if cost < min_cost:
                        min_cost = cost
                        min_edge = (visited_point, unvisited_point)
            
            if min_edge:
                mst_edges.append(min_edge)
                visited.add(min_edge[1])
        
        return mst_edges
    
    def _calculate_routing_cost(self, point1: RoutingPoint, point2: RoutingPoint) -> float:
        """Calculate routing cost between two points"""
        
        # Manhattan distance
        manhattan_dist = abs(point2.x - point1.x) + abs(point2.y - point1.y)
        
        # Layer change penalty
        layer_penalty = 0.0
        if point1.layer != point2.layer:
            layer_pair = tuple(sorted([point1.layer, point2.layer]))
            layer_penalty = self.via_costs.get(layer_pair, 10.0)
        
        # Layer cost
        avg_layer_cost = (self.layer_costs[point1.layer] + self.layer_costs[point2.layer]) / 2
        
        return manhattan_dist * avg_layer_cost + layer_penalty
    
    def _route_point_to_point(self, net_name: str, start: RoutingPoint, end: RoutingPoint) -> Tuple[bool, float]:
        """Route between two specific points using A* algorithm"""
        
        # If on same layer, try direct routing first
        if start.layer == end.layer:
            path = self._route_single_layer(start, end)
            if path:
                return self._create_segments_from_path(net_name, path)
        
        # Multi-layer routing using A*
        path = self._a_star_route(start, end)
        if path:
            return self._create_segments_from_path(net_name, path)
        
        return False, 0.0
    
    def _route_single_layer(self, start: RoutingPoint, end: RoutingPoint) -> Optional[List[RoutingPoint]]:
        """Route on a single layer using L-shaped or direct path"""
        
        # Try direct path first
        if self._is_path_clear(start, end):
            return [start, end]
        
        # Try L-shaped paths
        corner1 = RoutingPoint(start.x, end.y, start.layer)
        corner2 = RoutingPoint(end.x, start.y, start.layer)
        
        # Try horizontal first, then vertical
        if (self._is_path_clear(start, corner1) and self._is_path_clear(corner1, end)):
            return [start, corner1, end]
        
        # Try vertical first, then horizontal
        if (self._is_path_clear(start, corner2) and self._is_path_clear(corner2, end)):
            return [start, corner2, end]
        
        return None
    
    def _is_path_clear(self, start: RoutingPoint, end: RoutingPoint) -> bool:
        """Check if direct path between points is clear of obstacles"""
        
        # Simple obstacle checking - can be enhanced
        steps = max(1, int(abs(end.x - start.x) / self.routing_grid + abs(end.y - start.y) / self.routing_grid))
        
        for i in range(steps + 1):
            t = i / steps if steps > 0 else 0
            x = start.x + t * (end.x - start.x)
            y = start.y + t * (end.y - start.y)
            
            # Snap to grid
            x = round(x / self.routing_grid) * self.routing_grid
            y = round(y / self.routing_grid) * self.routing_grid
            
            if (x, y, start.layer) in self.obstacles:
                return False
        
        return True
    
    def _a_star_route(self, start: RoutingPoint, end: RoutingPoint) -> Optional[List[RoutingPoint]]:
        """A* pathfinding with layer changes"""
        
        open_set = [(0, start)]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self._heuristic(start, end)}
        
        while open_set:
            current = heapq.heappop(open_set)[1]
            
            if current == end:
                # Reconstruct path
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.append(start)
                return path[::-1]
            
            # Explore neighbors
            for neighbor in self._get_neighbors(current):
                if (neighbor.x, neighbor.y, neighbor.layer) in self.obstacles:
                    continue
                
                tentative_g = g_score[current] + self._edge_cost(current, neighbor)
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, end)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        return None  # No path found
    
    def _get_neighbors(self, point: RoutingPoint) -> List[RoutingPoint]:
        """Get neighboring routing points"""
        
        neighbors = []
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        
        # Same-layer neighbors
        for dx, dy in directions:
            new_x = point.x + dx * self.routing_grid
            new_y = point.y + dy * self.routing_grid
            
            # Check bounds
            if (0 <= new_x <= self.cell_layout.get_cell_width() and
                0 <= new_y <= self.cell_layout.height):
                neighbors.append(RoutingPoint(new_x, new_y, point.layer))
        
        # Layer change neighbors (vias)
        for layer in self.layers:
            if layer != point.layer:
                # Check if via is allowed between layers
                layer_pair = tuple(sorted([point.layer, layer]))
                if layer_pair in self.via_costs:
                    neighbors.append(RoutingPoint(point.x, point.y, layer))
        
        return neighbors
    
    def _edge_cost(self, point1: RoutingPoint, point2: RoutingPoint) -> float:
        """Calculate cost of moving between two points"""
        
        if point1.layer != point2.layer:
            # Via cost
            layer_pair = tuple(sorted([point1.layer, point2.layer]))
            return self.via_costs.get(layer_pair, 10.0)
        else:
            # Wire cost
            distance = math.sqrt((point2.x - point1.x)**2 + (point2.y - point1.y)**2)
            return distance * self.layer_costs[point1.layer]
    
    def _heuristic(self, point: RoutingPoint, target: RoutingPoint) -> float:
        """A* heuristic function"""
        manhattan_dist = abs(target.x - point.x) + abs(target.y - point.y)
        layer_penalty = 0 if point.layer == target.layer else 2.0
        return manhattan_dist + layer_penalty
    
    def _create_segments_from_path(self, net_name: str, path: List[RoutingPoint]) -> Tuple[bool, float]:
        """Create routing segments from path"""
        
        if len(path) < 2:
            return False, 0.0
        
        total_length = 0.0
        
        for i in range(len(path) - 1):
            start_point = path[i]
            end_point = path[i + 1]
            
            if start_point.layer != end_point.layer:
                # Add via
                bottom_layer, top_layer = sorted([start_point.layer, end_point.layer], 
                                               key=lambda x: self.layers.index(x))
                via = Via(start_point.x, start_point.y, bottom_layer, top_layer, net_name)
                self.vias.append(via)
            else:
                # Add wire segment
                segment = RoutingSegment(start_point, end_point, net_name)
                self.routed_segments.append(segment)
                total_length += segment.length()
        
        return True, total_length

if __name__ == "__main__":
    # Test transistor router
    from transistor_library import TransistorLibrary
    from transistor_placer import TransistorPlacer
    
    lib = TransistorLibrary()
    
    # Create test transistors (CMOS inverter)
    transistors = [
        TransistorInstance('MP1', lib.get_model('pmos_std'), 
                          {'gate': 'A', 'source': 'VDD', 'drain': 'Y', 'bulk': 'VDD'}, 2.0, 1.8),
        TransistorInstance('MN1', lib.get_model('nmos_std'),
                          {'gate': 'A', 'source': 'VSS', 'drain': 'Y', 'bulk': 'VSS'}, 2.0, 0.7)
    ]
    
    # Create cell layout
    cell_layout = CellLayout("test_inverter", 2.5)
    for t in transistors:
        cell_layout.add_transistor(t)
    
    # Route the circuit
    router = TransistorRouter(cell_layout)
    routing_result = router.route_all_nets(transistors)
    
    print(f"\nRouting Results:")
    print(f"  Success Rate: {routing_result['success_rate']:.1f}%")
    print(f"  Total Wirelength: {routing_result['total_wirelength']:.3f} μm")
    print(f"  Routed Segments: {len(routing_result['routed_segments'])}")
    print(f"  Vias: {len(routing_result['vias'])}")
    
    print("✅ Transistor routing test complete!")