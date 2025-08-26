#!/usr/bin/env python3
"""
Graphical Layout Plotter - Creates visual representation of the IC layout
"""

import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Rectangle, FancyBboxPatch
import numpy as np

def plot_layout(json_file="output_layout.json", save_file="layout_plot.png"):
    """Create graphical visualization of the layout"""
    
    # Read the layout data
    with open(json_file, 'r') as f:
        layout = json.load(f)
    
    # Get chip dimensions
    chip_width = layout['chip_dimensions']['width']
    chip_height = layout['chip_dimensions']['height']
    
    # Create figure and axis
    fig, ax = plt.subplots(1, 1, figsize=(12, 10))
    
    # Set up the plot
    ax.set_xlim(-2, chip_width + 2)
    ax.set_ylim(-2, chip_height + 2)
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)
    ax.set_xlabel('X Position (μm)', fontsize=12)
    ax.set_ylabel('Y Position (μm)', fontsize=12)
    ax.set_title('IC Layout - 4-Bit Adder Circuit\n50μm × 50μm Chip', fontsize=14, fontweight='bold')
    
    # Draw chip boundary
    chip_rect = Rectangle((0, 0), chip_width, chip_height, 
                         linewidth=3, edgecolor='black', facecolor='lightgray', alpha=0.1)
    ax.add_patch(chip_rect)
    
    # Color map for different gate types
    gate_colors = {
        'XOR2': '#FF6B6B',  # Red
        'AND2': '#4ECDC4',  # Teal
        'OR2': '#45B7D1',   # Blue
        'INV': '#96CEB4',   # Green
        'BUF': '#FFEAA7'    # Yellow
    }
    
    gate_symbols = {
        'XOR2': '⊕',
        'AND2': '&',
        'OR2': '|',
        'INV': '~',
        'BUF': 'B'
    }
    
    # Plot gates
    for gate in layout['gates']:
        x = gate['position']['x']
        y = gate['position']['y']
        width = gate['dimensions']['width']
        height = gate['dimensions']['height']
        gate_type = gate['type']
        
        # Get color for gate type
        color = gate_colors.get(gate_type, '#95A5A6')
        
        # Draw gate as rounded rectangle
        gate_rect = FancyBboxPatch(
            (x - width/2, y - height/2), width, height,
            boxstyle="round,pad=0.05",
            linewidth=2,
            edgecolor='darkblue',
            facecolor=color,
            alpha=0.8
        )
        ax.add_patch(gate_rect)
        
        # Add gate symbol
        symbol = gate_symbols.get(gate_type, '?')
        ax.text(x, y, symbol, ha='center', va='center', 
               fontsize=10, fontweight='bold', color='white')
        
        # Add gate name (smaller text below)
        ax.text(x, y - height/2 - 0.8, gate['name'], ha='center', va='top',
               fontsize=6, color='black', rotation=0)
    
    # Plot routing
    route_colors = plt.cm.Set3(np.linspace(0, 1, len(layout['routes'])))
    
    for i, route in enumerate(layout['routes']):
        color = route_colors[i]
        net_name = route['net_name']
        
        # Draw route segments
        for segment in route['segments']:
            if segment['type'] == 'wire':
                start_x = segment['start']['x']
                start_y = segment['start']['y']
                end_x = segment['end']['x']
                end_y = segment['end']['y']
                
                # Determine line style based on layer
                if segment['layer'] == 'METAL1':
                    linestyle = '-'
                    linewidth = 2
                elif segment['layer'] == 'METAL2':
                    linestyle = '--'
                    linewidth = 3
                else:
                    linestyle = ':'
                    linewidth = 1
                
                ax.plot([start_x, end_x], [start_y, end_y], 
                       color=color, linewidth=linewidth, linestyle=linestyle, alpha=0.7)
            
            elif segment['type'] == 'via':
                # Draw via as small circle
                via_x = segment['position']['x']
                via_y = segment['position']['y']
                via_circle = plt.Circle((via_x, via_y), 0.2, color='red', alpha=0.8)
                ax.add_patch(via_circle)
    
    # Add legend for gate types
    legend_elements = []
    for gate_type, color in gate_colors.items():
        if any(gate['type'] == gate_type for gate in layout['gates']):
            symbol = gate_symbols.get(gate_type, '?')
            legend_elements.append(patches.Rectangle((0, 0), 1, 1, facecolor=color, 
                                                   label=f'{gate_type} ({symbol})'))
    
    # Add routing legend
    legend_elements.append(plt.Line2D([0], [0], color='gray', linewidth=2, 
                                    linestyle='-', label='Metal1 (primary)'))
    legend_elements.append(plt.Line2D([0], [0], color='gray', linewidth=3, 
                                    linestyle='--', label='Metal2 (vias)'))
    legend_elements.append(patches.Circle((0, 0), 0.1, facecolor='red', 
                                        label='Via connections'))
    
    ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.15, 1))
    
    # Add statistics text box
    stats_text = f"""Layout Statistics:
• Gates: {len(layout['gates'])}
• Nets: {len(layout['routes'])}
• Total Wirelength: {sum(r['wirelength'] for r in layout['routes']):.1f} μm
• Chip Area: {chip_width}×{chip_height} μm²
• Gate Density: {len(layout['gates'])/(chip_width*chip_height)*1000:.1f} gates/mm²"""
    
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=9,
           verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(save_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    return save_file

def create_detailed_view(json_file="output_layout.json", save_file="layout_detailed.png"):
    """Create detailed view with gate labels and connections"""
    
    # Read the layout data
    with open(json_file, 'r') as f:
        layout = json.load(f)
    
    # Create figure with subplots
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    chip_width = layout['chip_dimensions']['width']
    chip_height = layout['chip_dimensions']['height']
    
    # Left plot: Gate placement
    ax1.set_xlim(-2, chip_width + 2)
    ax1.set_ylim(-2, chip_height + 2)
    ax1.set_aspect('equal')
    ax1.grid(True, alpha=0.3)
    ax1.set_xlabel('X Position (μm)')
    ax1.set_ylabel('Y Position (μm)')
    ax1.set_title('Gate Placement')
    
    # Draw chip boundary
    chip_rect1 = Rectangle((0, 0), chip_width, chip_height, 
                          linewidth=2, edgecolor='black', facecolor='none')
    ax1.add_patch(chip_rect1)
    
    gate_colors = {'XOR2': '#FF6B6B', 'AND2': '#4ECDC4', 'OR2': '#45B7D1'}
    
    # Plot gates with full labels
    for gate in layout['gates']:
        x = gate['position']['x']
        y = gate['position']['y']
        width = gate['dimensions']['width'] * 1.5  # Make gates bigger for visibility
        height = gate['dimensions']['height'] * 1.5
        gate_type = gate['type']
        
        color = gate_colors.get(gate_type, '#95A5A6')
        
        gate_rect = Rectangle(
            (x - width/2, y - height/2), width, height,
            linewidth=1,
            edgecolor='black',
            facecolor=color,
            alpha=0.7
        )
        ax1.add_patch(gate_rect)
        
        # Add full gate name
        ax1.text(x, y, gate['name'], ha='center', va='center',
               fontsize=6, fontweight='bold', rotation=90)
    
    # Right plot: Routing details
    ax2.set_xlim(-2, chip_width + 2)
    ax2.set_ylim(-2, chip_height + 2)
    ax2.set_aspect('equal')
    ax2.grid(True, alpha=0.3)
    ax2.set_xlabel('X Position (μm)')
    ax2.set_ylabel('Y Position (μm)')
    ax2.set_title('Routing Details')
    
    # Draw chip boundary
    chip_rect2 = Rectangle((0, 0), chip_width, chip_height, 
                          linewidth=2, edgecolor='black', facecolor='none')
    ax2.add_patch(chip_rect2)
    
    # Plot gates as small dots
    for gate in layout['gates']:
        x = gate['position']['x']
        y = gate['position']['y']
        ax2.plot(x, y, 'ko', markersize=4)
    
    # Plot detailed routing with net labels
    route_colors = plt.cm.tab10(np.linspace(0, 1, len(layout['routes'])))
    
    for i, route in enumerate(layout['routes']):
        color = route_colors[i]
        net_name = route['net_name']
        
        # Collect all points for this route
        route_points = []
        
        for segment in route['segments']:
            if segment['type'] == 'wire':
                start_x = segment['start']['x']
                start_y = segment['start']['y']
                end_x = segment['end']['x']
                end_y = segment['end']['y']
                
                route_points.extend([(start_x, start_y), (end_x, end_y)])
                
                ax2.plot([start_x, end_x], [start_y, end_y], 
                        color=color, linewidth=2, alpha=0.8)
        
        # Add net name at midpoint
        if route_points:
            mid_idx = len(route_points) // 2
            if mid_idx < len(route_points):
                mid_x, mid_y = route_points[mid_idx]
                ax2.text(mid_x, mid_y, net_name, ha='center', va='bottom',
                        fontsize=7, color=color, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(save_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    return save_file

if __name__ == "__main__":
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    
    # Create main layout plot
    print("Creating main layout visualization...")
    file1 = plot_layout()
    print(f"Saved as: {file1}")
    
    print("\nCreating detailed view...")
    file2 = create_detailed_view()
    print(f"Saved as: {file2}")
    
    print("\nGraphical layout visualizations complete!")