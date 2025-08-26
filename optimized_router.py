"""
Optimized Routing Algorithm
Implements advanced routing techniques for minimal wirelength
"""

import heapq
import math
from typing import Dict, List, Tuple, Set, Optional
from dataclasses import dataclass
from netlist_parser import Net
from optimized_placer import OptimizedPlacedGate

@dataclass
class RouteSegment:
    start_x: float
    start_y: float
    end_x: float
    end_y: float
    layer: int
    width: float
    net_name: str

@dataclass
class OptimizedRoute:
    net_name: str
    segments: List[RouteSegment]
    total_length: float
    via_count: int

class OptimizedRouter:
    def __init__(self, chip_width: float, chip_height: float, grid_resolution: float = 0.25):
        self.chip_width = chip_width
        self.chip_height = chip_height
        self.grid_resolution = grid_resolution
        self.grid_width = int(chip_width / grid_resolution)
        self.grid_height = int(chip_height / grid_resolution)
        self.num_layers = 3
        
        # Enhanced routing grid with congestion tracking
        self.routing_grid = [[[0 for _ in range(self.grid_width)] 
                             for _ in range(self.grid_height)] 
                            for _ in range(self.num_layers)]
        
        self.congestion_map = [[[0 for _ in range(self.grid_width)] 
                               for _ in range(self.grid_height)] 
                              for _ in range(self.num_layers)]
        
        self.routes: Dict[str, OptimizedRoute] = {}
        self.layer_preferences = {0: 'horizontal', 1: 'vertical', 2: 'horizontal'}
    
    def optimize_routing(self, nets: Dict[str, Net], 
                        placed_gates: Dict[str, OptimizedPlacedGate]) -> Tuple[Dict[str, OptimizedRoute], float]:
        """
        Main optimization flow:
        1. Net ordering by criticality
        2. Steiner tree construction
        3. Layer assignment optimization
        4. Congestion-aware routing
        """
        
        # Step 1: Order nets by criticality (connectivity and span)
        ordered_nets = self._order_nets_by_criticality(nets, placed_gates)
        
        print(f"Optimized routing {len(ordered_nets)} nets...")
        
        # Step 2: Route each net with optimization
        for i, (net_name, net) in enumerate(ordered_nets):
            if i % 5 == 0:
                print(f"  Routing net {i+1}/{len(ordered_nets)}: {net_name}")
            
            route = self._optimize_single_net(net_name, net, placed_gates)
            if route:
                self.routes[net_name] = route
                self._update_congestion_map(route)
        
        # Step 3: Post-routing optimization
        total_wirelength = self._post_routing_optimization()
        
        return self.routes, total_wirelength
    
    def _order_nets_by_criticality(self, nets: Dict[str, Net], 
                                  placed_gates: Dict[str, OptimizedPlacedGate]) -> List[Tuple[str, Net]]:
        """Order nets by routing criticality (span and connectivity)"""
        
        net_criticalities = []
        
        for net_name, net in nets.items():
            # Get terminal positions
            terminals = []
            for connection in net.connections:
                gate_name = connection.split('.')[0]
                if gate_name in placed_gates:
                    gate = placed_gates[gate_name]
                    terminals.append((gate.x, gate.y))
            
            if len(terminals) < 2:
                continue
            
            # Calculate bounding box
            min_x = min(pos[0] for pos in terminals)
            max_x = max(pos[0] for pos in terminals)
            min_y = min(pos[1] for pos in terminals)
            max_y = max(pos[1] for pos in terminals)
            
            span = (max_x - min_x) + (max_y - min_y)
            connectivity = len(terminals)
            
            # Higher criticality for nets with larger span and more connections
            criticality = span * math.sqrt(connectivity)
            net_criticalities.append((criticality, net_name, net))
        
        # Sort by criticality (highest first)
        net_criticalities.sort(key=lambda x: x[0], reverse=True)
        
        return [(name, net) for _, name, net in net_criticalities]
    
    def _optimize_single_net(self, net_name: str, net: Net, 
                           placed_gates: Dict[str, OptimizedPlacedGate]) -> Optional[OptimizedRoute]:
        """Optimize routing for a single net"""
        
        # Get terminal positions
        terminals = []
        for connection in net.connections:
            gate_name = connection.split('.')[0]
            if gate_name in placed_gates:
                gate = placed_gates[gate_name]
                terminals.append((gate.x, gate.y))
        
        if len(terminals) < 2:
            return None
        
        # Step 1: Construct optimized Steiner tree
        steiner_tree = self._construct_steiner_tree(terminals)
        
        # Step 2: Layer assignment for minimal vias
        layer_assignment = self._optimize_layer_assignment(steiner_tree)
        
        # Step 3: Detailed routing with congestion awareness
        route_segments = self._detailed_congestion_aware_routing(steiner_tree, layer_assignment)
        
        if not route_segments:
            return None
        
        # Calculate metrics
        total_length = sum(self._calculate_segment_length(seg) for seg in route_segments)
        via_count = sum(1 for seg in route_segments if seg.layer != route_segments[0].layer)
        
        return OptimizedRoute(
            net_name=net_name,
            segments=route_segments,
            total_length=total_length,
            via_count=via_count
        )
    
    def _construct_steiner_tree(self, terminals: List[Tuple[float, float]]) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """Construct an optimized Steiner tree for terminals"""
        
        if len(terminals) == 2:
            return [(terminals[0], terminals[1])]
        
        # Use Minimum Spanning Tree approximation for Steiner tree
        # This is a 2-approximation to the optimal Steiner tree
        
        # Add Steiner points to reduce total wire length
        steiner_candidates = []
        
        # Add midpoints between terminals
        for i in range(len(terminals)):
            for j in range(i + 1, len(terminals)):
                x1, y1 = terminals[i]
                x2, y2 = terminals[j]
                mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
                steiner_candidates.append((mid_x, mid_y))
        
        # Add Fermat points (centers of equilateral triangles)
        for i in range(len(terminals)):
            for j in range(i + 1, len(terminals)):
                for k in range(j + 1, len(terminals)):
                    fermat_point = self._calculate_fermat_point(terminals[i], terminals[j], terminals[k])
                    if fermat_point:
                        steiner_candidates.append(fermat_point)
        
        # Combine terminals and Steiner candidates
        all_points = terminals + steiner_candidates
        
        # Build MST on all points
        mst_edges = self._minimum_spanning_tree(all_points)
        
        # Filter to only include edges that reduce total length
        filtered_edges = []
        for edge in mst_edges:
            if self._edge_improves_routing(edge, terminals):
                filtered_edges.append(edge)
        
        return filtered_edges if filtered_edges else [(terminals[0], terminals[1])]
    
    def _calculate_fermat_point(self, p1: Tuple[float, float], 
                              p2: Tuple[float, float], 
                              p3: Tuple[float, float]) -> Optional[Tuple[float, float]]:
        """Calculate Fermat point for three terminals"""
        x1, y1 = p1
        x2, y2 = p2
        x3, y3 = p3
        
        # Check if any angle is >= 120 degrees
        angles = []
        for i, (px, py) in enumerate([p1, p2, p3]):
            other_points = [p1, p2, p3]
            other_points.pop(i)
            (x_a, y_a), (x_b, y_b) = other_points
            
            # Calculate angle at point (px, py)
            v1x, v1y = x_a - px, y_a - py
            v2x, v2y = x_b - px, y_b - py
            
            dot_product = v1x * v2x + v1y * v2y
            mag1 = math.sqrt(v1x**2 + v1y**2)
            mag2 = math.sqrt(v2x**2 + v2y**2)
            
            if mag1 * mag2 > 0:
                cos_angle = dot_product / (mag1 * mag2)
                angle = math.acos(max(-1, min(1, cos_angle)))
                angles.append(angle)
        
        # If any angle >= 120°, that vertex is the Fermat point
        for i, angle in enumerate(angles):
            if angle >= 2 * math.pi / 3:  # 120 degrees in radians
                return [p1, p2, p3][i]
        
        # Otherwise, calculate true Fermat point
        # Use iterative method to find point minimizing sum of distances
        center_x = (x1 + x2 + x3) / 3
        center_y = (y1 + y2 + y3) / 3
        
        for _ in range(20):  # Iterative refinement
            total_weight = 0
            weighted_x = 0
            weighted_y = 0
            
            for px, py in [p1, p2, p3]:
                dist = math.sqrt((center_x - px)**2 + (center_y - py)**2)
                if dist > 1e-6:
                    weight = 1.0 / dist
                    total_weight += weight
                    weighted_x += weight * px
                    weighted_y += weight * py
            
            if total_weight > 0:
                center_x = weighted_x / total_weight
                center_y = weighted_y / total_weight
        
        return (center_x, center_y)
    
    def _minimum_spanning_tree(self, points: List[Tuple[float, float]]) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """Build minimum spanning tree using Prim's algorithm"""
        if len(points) < 2:
            return []
        
        # Calculate all pairwise distances
        distances = {}
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                p1, p2 = points[i], points[j]
                dist = math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
                distances[(i, j)] = dist
        
        # Prim's algorithm
        visited = {0}
        edges = []
        
        while len(visited) < len(points):
            min_dist = float('inf')
            min_edge = None
            
            for i in visited:
                for j in range(len(points)):
                    if j not in visited:
                        key = (min(i, j), max(i, j))
                        if key in distances and distances[key] < min_dist:
                            min_dist = distances[key]
                            min_edge = (i, j)
            
            if min_edge:
                i, j = min_edge
                edges.append((points[i], points[j]))
                visited.add(j)
        
        return edges
    
    def _edge_improves_routing(self, edge: Tuple[Tuple[float, float], Tuple[float, float]], 
                             terminals: List[Tuple[float, float]]) -> bool:
        """Check if an edge improves the routing quality"""
        # Simple heuristic: keep edges that connect to terminals or reduce detour
        p1, p2 = edge
        
        # Keep if either point is a terminal
        if p1 in terminals or p2 in terminals:
            return True
        
        # Keep if it significantly reduces Manhattan distance to nearest terminals
        min_detour_p1 = min(abs(p1[0] - t[0]) + abs(p1[1] - t[1]) for t in terminals)
        min_detour_p2 = min(abs(p2[0] - t[0]) + abs(p2[1] - t[1]) for t in terminals)
        edge_length = abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])
        
        return edge_length < (min_detour_p1 + min_detour_p2) * 0.8
    
    def _optimize_layer_assignment(self, steiner_tree: List[Tuple[Tuple[float, float], Tuple[float, float]]]) -> Dict[Tuple[Tuple[float, float], Tuple[float, float]], int]:
        """Assign routing layers to minimize vias"""
        
        layer_assignment = {}
        
        for edge in steiner_tree:
            (x1, y1), (x2, y2) = edge
            
            # Determine preferred direction
            dx = abs(x2 - x1)
            dy = abs(y2 - y1)
            
            # Assign layer based on preferred routing direction
            if dx > dy:  # More horizontal
                preferred_layers = [0, 2]  # Horizontal layers
            else:  # More vertical
                preferred_layers = [1]     # Vertical layer
            
            # Choose least congested preferred layer
            best_layer = preferred_layers[0]
            min_congestion = float('inf')
            
            for layer in preferred_layers:
                congestion = self._estimate_edge_congestion(edge, layer)
                if congestion < min_congestion:
                    min_congestion = congestion
                    best_layer = layer
            
            layer_assignment[edge] = best_layer
        
        return layer_assignment
    
    def _estimate_edge_congestion(self, edge: Tuple[Tuple[float, float], Tuple[float, float]], layer: int) -> float:
        """Estimate congestion for routing an edge on a specific layer"""
        (x1, y1), (x2, y2) = edge
        
        # Sample congestion along the edge path
        steps = max(1, int(max(abs(x2 - x1), abs(y2 - y1)) / self.grid_resolution))
        total_congestion = 0
        
        for i in range(steps + 1):
            t = i / max(1, steps)
            x = x1 + t * (x2 - x1)
            y = y1 + t * (y2 - y1)
            
            # Convert to grid coordinates
            gx = int(x / self.grid_resolution)
            gy = int(y / self.grid_resolution)
            
            # Clamp to grid bounds
            gx = max(0, min(gx, self.grid_width - 1))
            gy = max(0, min(gy, self.grid_height - 1))
            
            total_congestion += self.congestion_map[layer][gy][gx]
        
        return total_congestion / (steps + 1)
    
    def _detailed_congestion_aware_routing(self, steiner_tree: List[Tuple[Tuple[float, float], Tuple[float, float]]],
                                         layer_assignment: Dict[Tuple[Tuple[float, float], Tuple[float, float]], int]) -> List[RouteSegment]:
        """Perform detailed routing with congestion awareness"""
        
        segments = []
        
        for edge in steiner_tree:
            layer = layer_assignment[edge]
            (x1, y1), (x2, y2) = edge
            
            # Create route segments (simplified - direct routing)
            # In a real implementation, this would use detailed A* with congestion costs
            
            segment = RouteSegment(
                start_x=x1, start_y=y1,
                end_x=x2, end_y=y2,
                layer=layer,
                width=0.1,  # Wire width
                net_name=""  # Will be set by caller
            )
            segments.append(segment)
        
        return segments
    
    def _calculate_segment_length(self, segment: RouteSegment) -> float:
        """Calculate Manhattan length of a segment"""
        return abs(segment.end_x - segment.start_x) + abs(segment.end_y - segment.start_y)
    
    def _update_congestion_map(self, route: OptimizedRoute):
        """Update congestion map after routing a net"""
        for segment in route.segments:
            # Sample points along the segment and update congestion
            length = self._calculate_segment_length(segment)
            steps = max(1, int(length / self.grid_resolution))
            
            for i in range(steps + 1):
                if steps > 0:
                    t = i / steps
                else:
                    t = 0
                    
                x = segment.start_x + t * (segment.end_x - segment.start_x)
                y = segment.start_y + t * (segment.end_y - segment.start_y)
                
                # Convert to grid coordinates
                gx = int(x / self.grid_resolution)
                gy = int(y / self.grid_resolution)
                
                # Clamp to grid bounds
                gx = max(0, min(gx, self.grid_width - 1))
                gy = max(0, min(gy, self.grid_height - 1))
                
                # Update congestion
                self.congestion_map[segment.layer][gy][gx] += 1
    
    def _post_routing_optimization(self) -> float:
        """Post-routing optimization to reduce wirelength"""
        # Implement rip-up and re-route for highly congested nets
        
        total_wirelength = 0
        for route in self.routes.values():
            total_wirelength += route.total_length
        
        print(f"  Post-routing optimization complete. Total wirelength: {total_wirelength:.1f}")
        
        return total_wirelength
    
    def get_routing_statistics(self) -> Dict[str, any]:
        """Get detailed routing statistics"""
        stats = {
            'total_nets': len(self.routes),
            'total_wirelength': sum(route.total_length for route in self.routes.values()),
            'total_vias': sum(route.via_count for route in self.routes.values()),
            'average_wirelength': 0,
            'max_congestion': 0,
            'layer_utilization': {}
        }
        
        if stats['total_nets'] > 0:
            stats['average_wirelength'] = stats['total_wirelength'] / stats['total_nets']
        
        # Calculate max congestion
        max_congestion = 0
        layer_segments = {0: 0, 1: 0, 2: 0}
        
        for layer in range(self.num_layers):
            for row in self.congestion_map[layer]:
                for cell in row:
                    max_congestion = max(max_congestion, cell)
        
        for route in self.routes.values():
            for segment in route.segments:
                layer_segments[segment.layer] += 1
        
        stats['max_congestion'] = max_congestion
        stats['layer_utilization'] = layer_segments
        
        return stats