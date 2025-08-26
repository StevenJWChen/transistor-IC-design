"""
Layout Output Generator
Generates layout files in various formats (GDS, DEF, LEF)
"""

import json
from typing import Dict, List, Tuple
from placer import PlacedGate
from router import Route, RoutingPoint

class LayoutGenerator:
    def __init__(self, chip_width: float, chip_height: float):
        self.chip_width = chip_width
        self.chip_height = chip_height
        self.layout_data = {
            'design_name': 'auto_generated_layout',
            'chip_dimensions': {'width': chip_width, 'height': chip_height},
            'gates': [],
            'routes': [],
            'layers': ['METAL1', 'METAL2', 'METAL3', 'VIA1', 'VIA2']
        }
    
    def generate_layout(self, placed_gates: Dict[str, PlacedGate], routes: Dict[str, Route]):
        """Generate complete layout from placement and routing results"""
        self._add_gates_to_layout(placed_gates)
        self._add_routes_to_layout(routes)
        return self.layout_data
    
    def _add_gates_to_layout(self, placed_gates: Dict[str, PlacedGate]):
        """Add placed gates to layout"""
        for gate_name, placed_gate in placed_gates.items():
            gate_info = {
                'name': gate_name,
                'type': placed_gate.gate.gate_type,
                'position': {'x': placed_gate.x, 'y': placed_gate.y},
                'dimensions': {'width': placed_gate.gate.width, 'height': placed_gate.gate.height},
                'inputs': placed_gate.gate.inputs,
                'outputs': placed_gate.gate.outputs,
                'orientation': 'R0'  # Default orientation
            }
            self.layout_data['gates'].append(gate_info)
    
    def _add_routes_to_layout(self, routes: Dict[str, Route]):
        """Add routes to layout"""
        for net_name, route in routes.items():
            route_info = {
                'net_name': net_name,
                'wirelength': route.wirelength,
                'segments': []
            }
            
            # Convert routing points to wire segments
            for i in range(len(route.points) - 1):
                start_point = route.points[i]
                end_point = route.points[i + 1]
                
                if start_point.layer == end_point.layer:
                    # Wire segment
                    segment = {
                        'type': 'wire',
                        'layer': self.layout_data['layers'][start_point.layer],
                        'start': {'x': start_point.x * 0.5, 'y': start_point.y * 0.5},
                        'end': {'x': end_point.x * 0.5, 'y': end_point.y * 0.5},
                        'width': 0.1
                    }
                else:
                    # Via
                    via_layer = f"VIA{min(start_point.layer, end_point.layer) + 1}"
                    segment = {
                        'type': 'via',
                        'layer': via_layer,
                        'position': {'x': start_point.x * 0.5, 'y': start_point.y * 0.5},
                        'from_layer': self.layout_data['layers'][start_point.layer],
                        'to_layer': self.layout_data['layers'][end_point.layer]
                    }
                
                route_info['segments'].append(segment)
            
            self.layout_data['routes'].append(route_info)
    
    def export_to_json(self, filename: str):
        """Export layout to JSON format"""
        with open(filename, 'w') as f:
            json.dump(self.layout_data, f, indent=2)
    
    def export_to_def(self, filename: str):
        """Export layout to DEF (Design Exchange Format)"""
        with open(filename, 'w') as f:
            # DEF header
            f.write(f"VERSION 5.8 ;\n")
            f.write(f"DESIGN {self.layout_data['design_name']} ;\n")
            f.write(f"UNITS DISTANCE MICRONS 1000 ;\n")
            f.write(f"DIEAREA ( 0 0 ) ( {int(self.chip_width * 1000)} {int(self.chip_height * 1000)} ) ;\n\n")
            
            # Components section
            f.write(f"COMPONENTS {len(self.layout_data['gates'])} ;\n")
            for gate in self.layout_data['gates']:
                x_pos = int(gate['position']['x'] * 1000)
                y_pos = int(gate['position']['y'] * 1000)
                f.write(f"- {gate['name']} {gate['type']} + PLACED ( {x_pos} {y_pos} ) {gate['orientation']} ;\n")
            f.write("END COMPONENTS\n\n")
            
            # Nets section
            f.write(f"NETS {len(self.layout_data['routes'])} ;\n")
            for route in self.layout_data['routes']:
                f.write(f"- {route['net_name']}\n")
                for segment in route['segments']:
                    if segment['type'] == 'wire':
                        start_x = int(segment['start']['x'] * 1000)
                        start_y = int(segment['start']['y'] * 1000)
                        end_x = int(segment['end']['x'] * 1000)
                        end_y = int(segment['end']['y'] * 1000)
                        width = int(segment['width'] * 1000)
                        f.write(f"  + ROUTED {segment['layer']} {width} ( {start_x} {start_y} ) ( {end_x} {end_y} )\n")
                f.write(";\n")
            f.write("END NETS\n\n")
            
            f.write("END DESIGN\n")
    
    def export_to_gds_text(self, filename: str):
        """Export layout to GDS text format (simplified)"""
        with open(filename, 'w') as f:
            f.write("HEADER 600\n")
            f.write("BGNLIB\n")
            f.write(f"LIBNAME {self.layout_data['design_name']}_lib\n")
            f.write("UNITS 0.001 1e-9\n")  # 1nm resolution
            
            f.write("BGNSTR\n")
            f.write(f"STRNAME {self.layout_data['design_name']}\n")
            
            # Add gates as rectangles
            for gate in self.layout_data['gates']:
                f.write("BOUNDARY\n")
                f.write("LAYER 1\n")  # Poly layer
                f.write("DATATYPE 0\n")
                
                x = int(gate['position']['x'] * 1000)
                y = int(gate['position']['y'] * 1000)
                w = int(gate['dimensions']['width'] * 1000)
                h = int(gate['dimensions']['height'] * 1000)
                
                f.write("XY\n")
                f.write(f"{x} {y}\n")
                f.write(f"{x + w} {y}\n")
                f.write(f"{x + w} {y + h}\n")
                f.write(f"{x} {y + h}\n")
                f.write(f"{x} {y}\n")
                f.write("ENDEL\n")
            
            # Add routes as paths
            for route in self.layout_data['routes']:
                for segment in route['segments']:
                    if segment['type'] == 'wire':
                        layer_map = {'METAL1': 10, 'METAL2': 11, 'METAL3': 12}
                        layer_num = layer_map.get(segment['layer'], 10)
                        
                        f.write("PATH\n")
                        f.write(f"LAYER {layer_num}\n")
                        f.write("DATATYPE 0\n")
                        f.write(f"WIDTH {int(segment['width'] * 1000)}\n")
                        
                        start_x = int(segment['start']['x'] * 1000)
                        start_y = int(segment['start']['y'] * 1000)
                        end_x = int(segment['end']['x'] * 1000)
                        end_y = int(segment['end']['y'] * 1000)
                        
                        f.write("XY\n")
                        f.write(f"{start_x} {start_y}\n")
                        f.write(f"{end_x} {end_y}\n")
                        f.write("ENDEL\n")
            
            f.write("ENDSTR\n")
            f.write("ENDLIB\n")
    
    def generate_layout_report(self) -> str:
        """Generate a summary report of the layout"""
        report = []
        report.append("=== LAYOUT GENERATION REPORT ===")
        report.append(f"Design Name: {self.layout_data['design_name']}")
        report.append(f"Chip Dimensions: {self.chip_width} x {self.chip_height} um")
        report.append(f"Total Gates: {len(self.layout_data['gates'])}")
        report.append(f"Total Nets: {len(self.layout_data['routes'])}")
        
        if self.layout_data['routes']:
            total_wirelength = sum(route['wirelength'] for route in self.layout_data['routes'])
            report.append(f"Total Wirelength: {total_wirelength:.2f} um")
            avg_wirelength = total_wirelength / len(self.layout_data['routes'])
            report.append(f"Average Net Length: {avg_wirelength:.2f} um")
        
        # Gate type distribution
        gate_types = {}
        for gate in self.layout_data['gates']:
            gate_type = gate['type']
            gate_types[gate_type] = gate_types.get(gate_type, 0) + 1
        
        report.append("\nGate Type Distribution:")
        for gate_type, count in gate_types.items():
            report.append(f"  {gate_type}: {count}")
        
        # Layer utilization
        layer_usage = {}
        for route in self.layout_data['routes']:
            for segment in route['segments']:
                if segment['type'] == 'wire':
                    layer = segment['layer']
                    layer_usage[layer] = layer_usage.get(layer, 0) + 1
        
        if layer_usage:
            report.append("\nLayer Usage:")
            for layer, count in layer_usage.items():
                report.append(f"  {layer}: {count} segments")
        
        return "\n".join(report)