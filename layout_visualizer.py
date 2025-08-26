#!/usr/bin/env python3
"""
Layout Visualizer - Creates ASCII art representation of the IC layout
"""

import json
import math

def create_layout_visualization(json_file="output_layout.json"):
    """Create ASCII visualization of the layout"""
    
    # Read the layout data
    with open(json_file, 'r') as f:
        layout = json.load(f)
    
    # Get chip dimensions
    chip_width = layout['chip_dimensions']['width']
    chip_height = layout['chip_dimensions']['height']
    
    # Create a grid (scale down for ASCII display)
    grid_width = 60
    grid_height = 40
    scale_x = chip_width / grid_width
    scale_y = chip_height / grid_height
    
    # Initialize grid with spaces
    grid = [[' ' for _ in range(grid_width)] for _ in range(grid_height)]
    
    # Add border
    for i in range(grid_height):
        grid[i][0] = '|'
        grid[i][grid_width-1] = '|'
    for j in range(grid_width):
        grid[0][j] = '-'
        grid[grid_height-1][j] = '-'
    grid[0][0] = '+'
    grid[0][grid_width-1] = '+'
    grid[grid_height-1][0] = '+'
    grid[grid_height-1][grid_width-1] = '+'
    
    # Place gates
    gate_positions = {}
    gate_symbols = {'XOR2': 'X', 'AND2': 'A', 'OR2': 'O', 'INV': 'I', 'BUF': 'B'}
    
    for gate in layout['gates']:
        x = int((gate['position']['x'] / scale_x))
        y = int((chip_height - gate['position']['y']) / scale_y)  # Flip Y for display
        
        # Ensure within bounds
        x = max(1, min(x, grid_width-2))
        y = max(1, min(y, grid_height-2))
        
        symbol = gate_symbols.get(gate['type'], '?')
        grid[y][x] = symbol
        gate_positions[gate['name']] = (x, y)
    
    # Add routing (simplified - show major connections)
    for route in layout['routes']:
        if len(route['segments']) > 0:
            # Just show start and end points of routes
            first_seg = route['segments'][0]
            last_seg = route['segments'][-1]
            
            if 'start' in first_seg:
                start_x = int(first_seg['start']['x'] / scale_x)
                start_y = int((chip_height - first_seg['start']['y']) / scale_y)
                start_x = max(1, min(start_x, grid_width-2))
                start_y = max(1, min(start_y, grid_height-2))
                if grid[start_y][start_x] == ' ':
                    grid[start_y][start_x] = '·'
            
            if 'end' in last_seg:
                end_x = int(last_seg['end']['x'] / scale_x)
                end_y = int((chip_height - last_seg['end']['y']) / scale_y)
                end_x = max(1, min(end_x, grid_width-2))
                end_y = max(1, min(end_y, grid_height-2))
                if grid[end_y][end_x] == ' ':
                    grid[end_y][end_x] = '·'
    
    # Convert grid to string
    result = []
    result.append("=" * 80)
    result.append("IC LAYOUT VISUALIZATION - 4-BIT ADDER")
    result.append("=" * 80)
    result.append(f"Chip Size: {chip_width} x {chip_height} μm")
    result.append("")
    result.append("Legend:")
    result.append("  X = XOR2 gates    A = AND2 gates    O = OR2 gates")
    result.append("  · = Wire routing points")
    result.append("")
    
    for i, row in enumerate(grid):
        # Add Y coordinates on the left
        if i == 0 or i == grid_height-1:
            result.append(''.join(row))
        else:
            y_coord = int((grid_height - i - 1) * scale_y)
            result.append(f"{y_coord:2d}" + ''.join(row))
    
    # Add X coordinates at bottom
    x_coords = "   "
    for j in range(0, grid_width, 10):
        x_coord = int(j * scale_x)
        x_coords += f"{x_coord:10d}"
    result.append(x_coords)
    
    result.append("")
    result.append("GATE DETAILS:")
    result.append("-" * 50)
    
    # Group gates by type
    gates_by_type = {}
    for gate in layout['gates']:
        gate_type = gate['type']
        if gate_type not in gates_by_type:
            gates_by_type[gate_type] = []
        gates_by_type[gate_type].append(gate)
    
    for gate_type, gates in sorted(gates_by_type.items()):
        result.append(f"\n{gate_type} Gates ({len(gates)}):")
        for gate in gates:
            result.append(f"  {gate['name']:12} at ({gate['position']['x']:4.0f}, {gate['position']['y']:4.0f})")
    
    result.append("")
    result.append("ROUTING SUMMARY:")
    result.append("-" * 50)
    
    for route in layout['routes']:
        segments = len(route['segments'])
        length = route['wirelength']
        result.append(f"  {route['net_name']:12} {segments:3d} segments, {length:6.1f} μm")
    
    result.append("")
    result.append("LAYOUT STATISTICS:")
    result.append("-" * 50)
    result.append(f"  Total Gates: {len(layout['gates'])}")
    result.append(f"  Total Nets: {len(layout['routes'])}")
    total_length = sum(route['wirelength'] for route in layout['routes'])
    result.append(f"  Total Wirelength: {total_length:.1f} μm")
    result.append(f"  Average Net Length: {total_length/len(layout['routes']):.1f} μm")
    
    return '\n'.join(result)

def create_detailed_floorplan():
    """Create a more detailed floorplan view"""
    
    result = []
    result.append("=" * 80)
    result.append("DETAILED FLOORPLAN - 4-BIT ADDER CIRCUIT")
    result.append("=" * 80)
    result.append("")
    result.append("Circuit Structure:")
    result.append("This is a 4-bit ripple carry adder with the following hierarchy:")
    result.append("")
    result.append("  Full Adder Bit 0:")
    result.append("    fa0_xor1 (XOR2): A0 ⊕ B0 → net_xor0")
    result.append("    fa0_and1 (AND2): A0 & B0 → net_and0")
    result.append("    fa0_xor2 (XOR2): net_xor0 ⊕ CIN → S0")
    result.append("    fa0_and2 (AND2): net_xor0 & CIN → net_and1")
    result.append("    fa0_or1  (OR2):  net_and0 | net_and1 → C0")
    result.append("")
    result.append("  Full Adder Bit 1:")
    result.append("    fa1_xor1 (XOR2): A1 ⊕ B1 → net_xor1")
    result.append("    fa1_and1 (AND2): A1 & B1 → net_and2")
    result.append("    fa1_xor2 (XOR2): net_xor1 ⊕ C0 → S1")
    result.append("    fa1_and2 (AND2): net_xor1 & C0 → net_and3")
    result.append("    fa1_or1  (OR2):  net_and2 | net_and3 → C1")
    result.append("")
    result.append("  Full Adder Bit 2:")
    result.append("    fa2_xor1 (XOR2): A2 ⊕ B2 → net_xor2")
    result.append("    fa2_and1 (AND2): A2 & B2 → net_and4")
    result.append("    fa2_xor2 (XOR2): net_xor2 ⊕ C1 → S2")
    result.append("    fa2_and2 (AND2): net_xor2 & C1 → net_and5")
    result.append("    fa2_or1  (OR2):  net_and4 | net_and5 → C2")
    result.append("")
    result.append("  Full Adder Bit 3:")
    result.append("    fa3_xor1 (XOR2): A3 ⊕ B3 → net_xor3")
    result.append("    fa3_and1 (AND2): A3 & B3 → net_and6")
    result.append("    fa3_xor2 (XOR2): net_xor3 ⊕ C2 → S3")
    result.append("    fa3_and2 (AND2): net_xor3 & C2 → net_and7")
    result.append("    fa3_or1  (OR2):  net_and6 | net_and7 → COUT")
    result.append("")
    
    return '\n'.join(result)

if __name__ == "__main__":
    # Create layout visualization
    layout_vis = create_layout_visualization()
    print(layout_vis)
    
    print("\n" * 3)
    
    # Create detailed floorplan
    floorplan = create_detailed_floorplan()
    print(floorplan)