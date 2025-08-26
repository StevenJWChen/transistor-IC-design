"""
Routing Algorithm for IC Layout
Implements maze routing with A* pathfinding
"""

import heapq
import math
from typing import Dict, List, Tuple, Set, Optional
from dataclasses import dataclass
from netlist_parser import Net
from placer import PlacedGate

@dataclass
class RoutingGrid:
    width: int
    height: int
    layers: int
    grid: List[List[List[int]]]  # [layer][y][x]
    
    def __post_init__(self):
        if not self.grid:
            self.grid = [[[0 for _ in range(self.width)] 
                         for _ in range(self.height)] 
                        for _ in range(self.layers)]

@dataclass
class RoutingPoint:
    x: int
    y: int
    layer: int
    
    def __hash__(self):
        return hash((self.x, self.y, self.layer))
    
    def __lt__(self, other):
        return (self.x, self.y, self.layer) < (other.x, other.y, other.layer)
    
    def __eq__(self, other):
        return (self.x, self.y, self.layer) == (other.x, other.y, other.layer)

@dataclass
class Route:
    net_name: str
    points: List[RoutingPoint]
    wirelength: float

class Router:
    def __init__(self, chip_width: float, chip_height: float, grid_resolution: float = 0.5):
        self.chip_width = chip_width
        self.chip_height = chip_height
        self.grid_resolution = grid_resolution
        self.grid_width = int(chip_width / grid_resolution)
        self.grid_height = int(chip_height / grid_resolution)
        self.num_layers = 3  # Metal 1, Metal 2, Metal 3
        
        self.routing_grid = RoutingGrid(
            width=self.grid_width,
            height=self.grid_height,
            layers=self.num_layers,
            grid=[]
        )
        
        self.routes: Dict[str, Route] = {}
        self.blocked_points: Set[RoutingPoint] = set()
    
    def route_nets(self, nets: Dict[str, Net], placed_gates: Dict[str, PlacedGate]) -> Dict[str, Route]:
        """Route all nets using sequential routing"""
        # Sort nets by criticality (number of pins)
        sorted_nets = sorted(nets.items(), key=lambda x: len(x[1].connections), reverse=True)
        
        for net_name, net in sorted_nets:
            route = self._route_net(net_name, net, placed_gates)
            if route:
                self.routes[net_name] = route
                self._mark_route_as_occupied(route)
        
        return self.routes
    
    def _route_net(self, net_name: str, net: Net, placed_gates: Dict[str, PlacedGate]) -> Optional[Route]:
        """Route a single net using Steiner tree approximation"""
        # Get terminal positions
        terminals = []
        for connection in net.connections:
            gate_name = connection.split('.')[0]
            if gate_name in placed_gates:
                gate = placed_gates[gate_name]
                # Convert to grid coordinates
                grid_x = int(gate.x / self.grid_resolution)
                grid_y = int(gate.y / self.grid_resolution)
                terminals.append(RoutingPoint(grid_x, grid_y, 0))  # Start on layer 0
        
        if len(terminals) < 2:
            return None
        
        # Use minimum spanning tree approach for multi-terminal nets
        route_points = []
        connected_terminals = {terminals[0]}
        remaining_terminals = set(terminals[1:])
        
        while remaining_terminals:
            # Find closest unconnected terminal
            min_distance = float('inf')
            best_path = None
            best_terminal = None
            
            for connected_term in connected_terminals:
                for remaining_term in remaining_terminals:
                    path = self._find_path(connected_term, remaining_term)
                    if path:
                        distance = len(path)
                        if distance < min_distance:
                            min_distance = distance
                            best_path = path
                            best_terminal = remaining_term
            
            if best_path:
                route_points.extend(best_path[1:])  # Skip first point to avoid duplicates
                connected_terminals.add(best_terminal)
                remaining_terminals.remove(best_terminal)
            else:
                # Failed to route
                return None
        
        # Calculate total wirelength
        wirelength = sum(self._manhattan_distance(route_points[i], route_points[i+1])
                        for i in range(len(route_points)-1))
        
        return Route(net_name=net_name, points=route_points, wirelength=wirelength)
    
    def _find_path(self, start: RoutingPoint, end: RoutingPoint) -> Optional[List[RoutingPoint]]:
        """Find path between two points using A* algorithm"""
        open_set = [(0, start)]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self._manhattan_distance(start, end)}
        
        while open_set:
            current_f, current = heapq.heappop(open_set)
            
            if current == end:
                # Reconstruct path
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.append(start)
                return list(reversed(path))
            
            for neighbor in self._get_neighbors(current):
                if self._is_blocked(neighbor):
                    continue
                
                tentative_g = g_score[current] + self._get_edge_cost(current, neighbor)
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._manhattan_distance(neighbor, end)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        return None  # No path found
    
    def _get_neighbors(self, point: RoutingPoint) -> List[RoutingPoint]:
        """Get valid neighboring points"""
        neighbors = []
        
        # Same layer neighbors (horizontal/vertical)
        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            new_x, new_y = point.x + dx, point.y + dy
            if 0 <= new_x < self.grid_width and 0 <= new_y < self.grid_height:
                neighbors.append(RoutingPoint(new_x, new_y, point.layer))
        
        # Via connections to adjacent layers
        for layer_offset in [-1, 1]:
            new_layer = point.layer + layer_offset
            if 0 <= new_layer < self.num_layers:
                neighbors.append(RoutingPoint(point.x, point.y, new_layer))
        
        return neighbors
    
    def _is_blocked(self, point: RoutingPoint) -> bool:
        """Check if a routing point is blocked"""
        if point in self.blocked_points:
            return True
        
        # Check routing grid occupancy
        if (0 <= point.x < self.grid_width and 
            0 <= point.y < self.grid_height and 
            0 <= point.layer < self.num_layers):
            return self.routing_grid.grid[point.layer][point.y][point.x] != 0
        
        return True  # Out of bounds
    
    def _get_edge_cost(self, point1: RoutingPoint, point2: RoutingPoint) -> float:
        """Calculate cost of routing between two adjacent points"""
        if point1.layer != point2.layer:
            return 2.0  # Via cost
        else:
            return 1.0  # Wire cost
    
    def _manhattan_distance(self, point1: RoutingPoint, point2: RoutingPoint) -> float:
        """Calculate Manhattan distance between two points"""
        return abs(point1.x - point2.x) + abs(point1.y - point2.y) + abs(point1.layer - point2.layer)
    
    def _mark_route_as_occupied(self, route: Route):
        """Mark routing grid cells as occupied by this route"""
        for point in route.points:
            if (0 <= point.x < self.grid_width and 
                0 <= point.y < self.grid_height and 
                0 <= point.layer < self.num_layers):
                self.routing_grid.grid[point.layer][point.y][point.x] = 1
                self.blocked_points.add(point)
    
    def get_routing_congestion(self) -> float:
        """Calculate routing congestion metric"""
        total_capacity = self.grid_width * self.grid_height * self.num_layers
        used_capacity = len(self.blocked_points)
        return used_capacity / total_capacity if total_capacity > 0 else 0.0
    
    def get_total_wirelength(self) -> float:
        """Calculate total routed wirelength"""
        return sum(route.wirelength for route in self.routes.values())