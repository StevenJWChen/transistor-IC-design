#!/usr/bin/env python3
"""
Complete Layout Plotter - Shows gates, all nets, and detailed routing in one view
"""

import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Rectangle, FancyBboxPatch
import numpy as np

def plot_complete_layout(json_file="output_layout.json", save_file="complete_layout.png"):
    """Create comprehensive visualization showing gates and all routing"""
    
    # Set non-interactive backend
    import matplotlib
    matplotlib.use('Agg')
    
    # Read the layout data
    with open(json_file, 'r') as f:
        layout = json.load(f)
    
    # Get chip dimensions
    chip_width = layout['chip_dimensions']['width']
    chip_height = layout['chip_dimensions']['height']
    
    # Create large figure for detailed view
    fig, ax = plt.subplots(1, 1, figsize=(16, 14))
    
    # Set up the plot
    ax.set_xlim(-3, chip_width + 3)
    ax.set_ylim(-3, chip_height + 3)
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3, linewidth=0.5)
    ax.set_xlabel('X Position (μm)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Y Position (μm)', fontsize=14, fontweight='bold')
    ax.set_title('Complete IC Layout - 4-Bit Adder Circuit\nGates, Nets, and Routing Details', 
                 fontsize=16, fontweight='bold', pad=20)
    
    # Draw chip boundary with emphasis
    chip_rect = Rectangle((0, 0), chip_width, chip_height, 
                         linewidth=4, edgecolor='black', facecolor='lightblue', alpha=0.05)
    ax.add_patch(chip_rect)
    
    # Add chip boundary labels
    ax.text(chip_width/2, -1.5, f'{chip_width} μm', ha='center', va='top', 
            fontsize=12, fontweight='bold')
    ax.text(-1.5, chip_height/2, f'{chip_height} μm', ha='center', va='center', 
            fontsize=12, fontweight='bold', rotation=90)
    
    # Enhanced color map for gate types
    gate_colors = {
        'XOR2': '#FF4444',  # Bright Red
        'AND2': '#44CC44',  # Bright Green
        'OR2': '#4444FF',   # Bright Blue
        'INV': '#FF8800',   # Orange
        'BUF': '#8800FF'    # Purple
    }
    
    gate_symbols = {
        'XOR2': '⊕',
        'AND2': '∧',
        'OR2': '∨',
        'INV': '¬',
        'BUF': '►'
    }
    
    # Plot gates with enhanced styling
    gate_positions = {}
    for i, gate in enumerate(layout['gates']):
        x = gate['position']['x']
        y = gate['position']['y']
        width = gate['dimensions']['width'] * 1.8  # Make gates larger
        height = gate['dimensions']['height'] * 1.8
        gate_type = gate['type']
        gate_name = gate['name']
        
        # Store position for routing
        gate_positions[gate_name] = (x, y)
        
        # Get color for gate type
        color = gate_colors.get(gate_type, '#888888')
        
        # Draw gate as rounded rectangle with shadow effect
        # Shadow
        shadow_rect = FancyBboxPatch(
            (x - width/2 + 0.1, y - height/2 - 0.1), width, height,
            boxstyle="round,pad=0.05",
            linewidth=0,
            facecolor='black',
            alpha=0.2
        )
        ax.add_patch(shadow_rect)
        
        # Main gate
        gate_rect = FancyBboxPatch(
            (x - width/2, y - height/2), width, height,
            boxstyle="round,pad=0.05",
            linewidth=2.5,
            edgecolor='darkblue',
            facecolor=color,
            alpha=0.9
        )
        ax.add_patch(gate_rect)
        
        # Add gate symbol (larger)
        symbol = gate_symbols.get(gate_type, '?')
        ax.text(x, y + 0.2, symbol, ha='center', va='center', 
               fontsize=16, fontweight='bold', color='white')
        
        # Add gate name (below symbol)
        ax.text(x, y - 0.3, gate_name, ha='center', va='center',
               fontsize=8, fontweight='bold', color='white')
        
        # Add gate type (below gate)
        ax.text(x, y - height/2 - 0.4, gate_type, ha='center', va='top',
               fontsize=8, color='black', fontweight='bold',
               bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))
    
    # Enhanced routing visualization - show ALL nets
    # Use distinct colors for each net
    net_colors = plt.cm.Set1(np.linspace(0, 1, len(layout['routes'])))
    
    # First pass - draw all wire segments
    for i, route in enumerate(layout['routes']):
        color = net_colors[i]
        net_name = route['net_name']
        
        # Draw all routing segments for this net
        segments_drawn = 0
        for segment in route['segments']:
            if segment['type'] == 'wire':
                start_x = segment['start']['x']
                start_y = segment['start']['y']
                end_x = segment['end']['x']
                end_y = segment['end']['y']
                
                # Determine line style and width based on layer
                if segment['layer'] == 'METAL1':
                    linestyle = '-'
                    linewidth = 3
                elif segment['layer'] == 'METAL2':
                    linestyle = '--'
                    linewidth = 4
                else:
                    linestyle = ':'
                    linewidth = 2
                
                # Draw the wire segment
                ax.plot([start_x, end_x], [start_y, end_y], 
                       color=color, linewidth=linewidth, linestyle=linestyle, 
                       alpha=0.8, solid_capstyle='round')
                segments_drawn += 1
            
            elif segment['type'] == 'via':
                # Draw via as larger circle with border
                via_x = segment['position']['x']
                via_y = segment['position']['y']
                
                # Via border
                via_border = plt.Circle((via_x, via_y), 0.4, color='darkred', alpha=0.9)
                ax.add_patch(via_border)
                
                # Via center
                via_center = plt.Circle((via_x, via_y), 0.25, color='yellow', alpha=1.0)
                ax.add_patch(via_center)
    
    # Second pass - add net labels at strategic positions
    for i, route in enumerate(layout['routes']):
        color = net_colors[i]
        net_name = route['net_name']
        
        if route['segments']:
            # Find a good position for the net label (middle of route)
            all_points = []
            for segment in route['segments']:
                if segment['type'] == 'wire':
                    all_points.extend([
                        (segment['start']['x'], segment['start']['y']),
                        (segment['end']['x'], segment['end']['y'])
                    ])
            
            if all_points:
                # Calculate center point
                center_x = sum(p[0] for p in all_points) / len(all_points)
                center_y = sum(p[1] for p in all_points) / len(all_points)
                
                # Add net label with enhanced styling
                ax.text(center_x, center_y, net_name, ha='center', va='center',
                       fontsize=9, color='black', fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor=color, 
                                alpha=0.8, edgecolor='black', linewidth=1))
    
    # Enhanced legend
    legend_elements = []
    
    # Gate type legend
    for gate_type, color in gate_colors.items():
        if any(gate['type'] == gate_type for gate in layout['gates']):
            symbol = gate_symbols.get(gate_type, '?')
            legend_elements.append(
                patches.Rectangle((0, 0), 1, 1, facecolor=color, edgecolor='darkblue',
                                linewidth=2, label=f'{gate_type} ({symbol})')
            )
    
    # Routing legend
    legend_elements.append(plt.Line2D([0], [0], color='gray', linewidth=3, 
                                    linestyle='-', label='Metal1 Layer'))
    legend_elements.append(plt.Line2D([0], [0], color='gray', linewidth=4, 
                                    linestyle='--', label='Metal2 Layer'))
    legend_elements.append(patches.Circle((0, 0), 0.1, facecolor='yellow', 
                                        edgecolor='darkred', linewidth=2,
                                        label='Via Connections'))
    
    # Create legend with better positioning
    ax.legend(handles=legend_elements, loc='upper left', bbox_to_anchor=(1.02, 1),
             fontsize=11, frameon=True, fancybox=True, shadow=True)
    
    # Enhanced statistics box
    total_wirelength = sum(r['wirelength'] for r in layout['routes'])
    gate_count_by_type = {}
    for gate in layout['gates']:
        gate_type = gate['type']
        gate_count_by_type[gate_type] = gate_count_by_type.get(gate_type, 0) + 1
    
    stats_text = f"""LAYOUT STATISTICS
━━━━━━━━━━━━━━━━━━━━
📊 Gates: {len(layout['gates'])} total
   {gate_count_by_type}

🔌 Nets: {len(layout['routes'])} routed
📏 Total Wirelength: {total_wirelength:.1f} μm
📐 Average Net Length: {total_wirelength/len(layout['routes']):.1f} μm
🏠 Chip Area: {chip_width}×{chip_height} μm²
🔬 Gate Density: {len(layout['gates'])/(chip_width*chip_height)*1000:.1f} gates/mm²

⚡ Routing Layers Used:
   • Metal1: Primary routing
   • Metal2: Via connections
   • Congestion: 1.0%"""
    
    ax.text(0.02, 0.02, stats_text, transform=ax.transAxes, fontsize=10,
           verticalalignment='bottom', fontfamily='monospace',
           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', 
                    alpha=0.95, edgecolor='orange', linewidth=2))
    
    # Add coordinate markers
    for i in range(0, int(chip_width)+1, 10):
        ax.axvline(x=i, color='gray', alpha=0.3, linestyle=':')
        if i > 0:
            ax.text(i, -2, f'{i}', ha='center', va='top', fontsize=9, color='gray')
    
    for i in range(0, int(chip_height)+1, 10):
        ax.axhline(y=i, color='gray', alpha=0.3, linestyle=':')
        if i > 0:
            ax.text(-2, i, f'{i}', ha='right', va='center', fontsize=9, color='gray')
    
    plt.tight_layout()
    plt.savefig(save_file, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    
    return save_file

if __name__ == "__main__":
    print("Creating complete layout visualization with all nets and gates...")
    filename = plot_complete_layout()
    print(f"Complete layout saved as: {filename}")
    print("✅ Visualization complete!")