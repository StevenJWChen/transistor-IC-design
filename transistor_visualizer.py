#!/usr/bin/env python3
"""
Comprehensive Transistor Layout Visualizer
Shows detailed transistor placement, routing, and power rails
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon
import numpy as np
from typing import List, Dict, Tuple
from transistor_library import TransistorInstance, CellLayout, PowerRail
from transistor_router import RoutingSegment, Via

class TransistorLayoutVisualizer:
    """Advanced visualizer for transistor-level layouts"""
    
    def __init__(self):
        self.layer_colors = {
            'poly': '#8B4513',      # Brown for polysilicon
            'metal1': '#4169E1',    # Royal blue for metal1
            'metal2': '#DC143C',    # Crimson for metal2  
            'metal3': '#FFD700',    # Gold for metal3
            'diffusion': '#90EE90', # Light green for diffusion
            'nwell': '#FFE4E1',     # Misty rose for n-well
            'pwell': '#E6E6FA'      # Lavender for p-well
        }
        
        self.layer_line_styles = {
            'poly': '-',
            'metal1': '-', 
            'metal2': '--',
            'metal3': '-.'
        }
        
    def visualize_transistor_layout(self, cell_layout: CellLayout, routing_segments: List[RoutingSegment] = None, 
                                   vias: List[Via] = None, filename: str = 'transistor_layout.png'):
        """Create comprehensive transistor layout visualization"""
        
        fig, ax = plt.subplots(1, 1, figsize=(16, 10))
        
        # Set up the plot
        cell_width = cell_layout.get_cell_width()
        ax.set_xlim(-0.5, cell_width + 0.5)
        ax.set_ylim(-0.5, cell_layout.height + 0.5)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3, linewidth=0.5)
        ax.set_xlabel('X Position (μm)', fontsize=12)
        ax.set_ylabel('Y Position (μm)', fontsize=12)
        
        # Draw cell boundary
        cell_rect = Rectangle((0, 0), cell_width, cell_layout.height, 
                            linewidth=3, edgecolor='black', facecolor='white', alpha=0.1)
        ax.add_patch(cell_rect)
        
        # Draw power rails first (background)
        self._draw_power_rails(ax, cell_layout)
        
        # Draw wells (background)
        self._draw_wells(ax, cell_layout)
        
        # Draw transistors
        self._draw_transistors(ax, cell_layout.transistors)
        
        # Draw routing segments
        if routing_segments:
            self._draw_routing_segments(ax, routing_segments)
            
        # Draw vias
        if vias:
            self._draw_vias(ax, vias)
        
        # Add title and statistics
        stats_text = self._generate_statistics(cell_layout, routing_segments, vias)
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=10,
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.9))
        
        # Add legend
        self._add_legend(ax)
        
        plt.title('TRANSISTOR-LEVEL IC LAYOUT\nCMOS Circuit: Detailed Placement & Routing', 
                 fontsize=16, fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return filename
    
    def _draw_power_rails(self, ax, cell_layout: CellLayout):
        """Draw power and ground rails"""
        
        cell_width = cell_layout.get_cell_width()
        
        for power_rail in cell_layout.power_rails:
            rail_rect = Rectangle((0, power_rail.position - power_rail.width/2), 
                                cell_width, power_rail.width,
                                facecolor=self.layer_colors['metal1'], alpha=0.7,
                                edgecolor='darkblue', linewidth=2)
            ax.add_patch(rail_rect)
            
            # Add rail label
            ax.text(cell_width/2, power_rail.position, power_rail.name, 
                   ha='center', va='center', fontsize=10, fontweight='bold', color='white')
    
    def _draw_wells(self, ax, cell_layout: CellLayout):
        """Draw n-well and p-well regions"""
        
        cell_width = cell_layout.get_cell_width()
        
        # N-well (upper half for PMOS)
        nwell_rect = Rectangle((0, cell_layout.height/2), cell_width, cell_layout.height/2,
                             facecolor=self.layer_colors['nwell'], alpha=0.3,
                             edgecolor='red', linewidth=1, linestyle='--')
        ax.add_patch(nwell_rect)
        ax.text(0.1, cell_layout.height*0.95, 'N-Well', fontsize=8, color='red')
        
        # P-well (lower half for NMOS)  
        pwell_rect = Rectangle((0, 0), cell_width, cell_layout.height/2,
                             facecolor=self.layer_colors['pwell'], alpha=0.3,
                             edgecolor='blue', linewidth=1, linestyle='--')
        ax.add_patch(pwell_rect)
        ax.text(0.1, cell_layout.height*0.05, 'P-Well', fontsize=8, color='blue')
    
    def _draw_transistors(self, ax, transistors: List[TransistorInstance]):
        """Draw individual transistors with detailed geometry"""
        
        for transistor in transistors:
            # Get transistor dimensions and position
            width, height = transistor.model.get_physical_dimensions()
            x, y = transistor.x, transistor.y
            
            # Draw transistor body (diffusion regions)
            if transistor.model.type == 'pmos':
                body_color = '#FF69B4'  # Hot pink for PMOS
                text_color = 'white'
            else:
                body_color = '#32CD32'  # Lime green for NMOS
                text_color = 'black'
            
            # Main transistor body
            body_rect = FancyBboxPatch((x - width/2, y - height/2), width, height,
                                     boxstyle="round,pad=0.02", 
                                     facecolor=body_color, alpha=0.8,
                                     edgecolor='black', linewidth=1.5)
            ax.add_patch(body_rect)
            
            # Draw gate (polysilicon)
            gate_width = width * 1.2  # Gate extends beyond active area
            gate_height = 0.1
            gate_rect = Rectangle((x - gate_width/2, y - gate_height/2), gate_width, gate_height,
                                facecolor=self.layer_colors['poly'], alpha=0.9,
                                edgecolor='darkred', linewidth=2)
            ax.add_patch(gate_rect)
            
            # Draw source/drain contacts
            contact_size = 0.06
            
            # Source contact (left)
            source_x = x - width/2 + contact_size
            source_contact = Rectangle((source_x - contact_size/2, y - contact_size/2), 
                                     contact_size, contact_size,
                                     facecolor='silver', edgecolor='black', linewidth=1)
            ax.add_patch(source_contact)
            
            # Drain contact (right)
            drain_x = x + width/2 - contact_size  
            drain_contact = Rectangle((drain_x - contact_size/2, y - contact_size/2),
                                    contact_size, contact_size,
                                    facecolor='silver', edgecolor='black', linewidth=1)
            ax.add_patch(drain_contact)
            
            # Draw gate contact
            gate_contact = Rectangle((x - contact_size/2, y + height/2 + 0.05), 
                                   contact_size, contact_size,
                                   facecolor='silver', edgecolor='black', linewidth=1)
            ax.add_patch(gate_contact)
            
            # Add transistor label
            ax.text(x, y, transistor.name, ha='center', va='center', 
                   fontsize=8, fontweight='bold', color=text_color)
            
            # Add size annotation
            size_text = f"W={transistor.model.width:.1f}μ\nL={transistor.model.length:.2f}μ"
            ax.text(x, y - height/2 - 0.15, size_text, ha='center', va='top',
                   fontsize=6, color='darkblue')
            
            # Draw terminal labels and connections
            terminals = transistor.get_terminal_positions()
            for terminal_name, (tx, ty) in terminals.items():
                # Terminal label
                ax.text(tx, ty, terminal_name[0].upper(), ha='center', va='center',
                       fontsize=6, fontweight='bold', 
                       bbox=dict(boxstyle='circle,pad=0.1', facecolor='yellow', alpha=0.8))
                
                # Net name
                net_name = transistor.connections.get(terminal_name, '')
                if net_name and not self._is_power_net(net_name):
                    ax.text(tx + 0.1, ty + 0.1, net_name, ha='left', va='bottom',
                           fontsize=6, color='purple')
    
    def _draw_routing_segments(self, ax, routing_segments: List[RoutingSegment]):
        """Draw routing segments with layer-specific styling"""
        
        for segment in routing_segments:
            layer = segment.start.layer
            color = self.layer_colors.get(layer, 'gray')
            linestyle = self.layer_line_styles.get(layer, '-')
            
            # Line width based on segment width
            linewidth = max(2, segment.width * 20)  # Scale for visibility
            
            # Draw the routing segment
            ax.plot([segment.start.x, segment.end.x], 
                   [segment.start.y, segment.end.y],
                   color=color, linewidth=linewidth, linestyle=linestyle, alpha=0.8)
            
            # Add net label for longer segments
            if segment.length() > 0.5 and not self._is_power_net(segment.net_name):
                mid_x = (segment.start.x + segment.end.x) / 2
                mid_y = (segment.start.y + segment.end.y) / 2
                ax.text(mid_x, mid_y, segment.net_name, ha='center', va='center',
                       fontsize=6, bbox=dict(boxstyle='round,pad=0.2', 
                                           facecolor='white', alpha=0.8))
    
    def _draw_vias(self, ax, vias: List[Via]):
        """Draw vias between routing layers"""
        
        for via in vias:
            # Via represented as a square with layer colors
            via_size = 0.08
            
            # Bottom layer (darker)
            bottom_color = self.layer_colors.get(via.bottom_layer, 'gray')
            bottom_square = Rectangle((via.x - via_size/2, via.y - via_size/2),
                                    via_size, via_size,
                                    facecolor=bottom_color, alpha=0.8,
                                    edgecolor='black', linewidth=1)
            ax.add_patch(bottom_square)
            
            # Top layer (lighter, smaller)
            top_color = self.layer_colors.get(via.top_layer, 'lightgray')
            top_size = via_size * 0.7
            top_square = Rectangle((via.x - top_size/2, via.y - top_size/2),
                                 top_size, top_size,
                                 facecolor=top_color, alpha=0.9,
                                 edgecolor='black', linewidth=1)
            ax.add_patch(top_square)
            
            # Via label
            ax.text(via.x, via.y, '◊', ha='center', va='center',
                   fontsize=8, fontweight='bold', color='white')
    
    def _add_legend(self, ax):
        """Add comprehensive legend"""
        
        legend_elements = []
        
        # Transistor types
        legend_elements.extend([
            patches.Rectangle((0, 0), 1, 1, facecolor='#FF69B4', label='PMOS Transistor'),
            patches.Rectangle((0, 0), 1, 1, facecolor='#32CD32', label='NMOS Transistor')
        ])
        
        # Layers
        for layer, color in self.layer_colors.items():
            if layer in ['poly', 'metal1', 'metal2', 'metal3']:
                linestyle = self.layer_line_styles.get(layer, '-')
                legend_elements.append(
                    plt.Line2D([0], [0], color=color, linewidth=3, linestyle=linestyle,
                              label=f'{layer.capitalize()} Layer')
                )
        
        # Wells
        legend_elements.extend([
            patches.Rectangle((0, 0), 1, 1, facecolor=self.layer_colors['nwell'], 
                            alpha=0.5, label='N-Well'),
            patches.Rectangle((0, 0), 1, 1, facecolor=self.layer_colors['pwell'], 
                            alpha=0.5, label='P-Well')
        ])
        
        # Special elements
        legend_elements.extend([
            patches.Rectangle((0, 0), 1, 1, facecolor='silver', label='Contacts'),
            plt.Line2D([0], [0], marker='d', color='w', markerfacecolor='black',
                      markersize=8, label='Vias')
        ])
        
        ax.legend(handles=legend_elements, loc='upper right', fontsize=8)
    
    def _generate_statistics(self, cell_layout: CellLayout, routing_segments: List[RoutingSegment] = None,
                           vias: List[Via] = None) -> str:
        """Generate layout statistics text"""
        
        transistor_count = len(cell_layout.transistors)
        nmos_count = sum(1 for t in cell_layout.transistors if t.model.type == 'nmos')
        pmos_count = sum(1 for t in cell_layout.transistors if t.model.type == 'pmos')
        
        cell_area = cell_layout.get_cell_width() * cell_layout.height
        
        stats = f"""TRANSISTOR LAYOUT STATISTICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 DEVICE COUNT:
  • Total Transistors: {transistor_count}
  • NMOS: {nmos_count} | PMOS: {pmos_count}
  • Complementary Pairs: {min(nmos_count, pmos_count)}

📐 PHYSICAL DIMENSIONS:
  • Cell Width: {cell_layout.get_cell_width():.3f} μm
  • Cell Height: {cell_layout.height:.1f} μm  
  • Total Area: {cell_area:.3f} μm²"""
        
        if routing_segments:
            total_wirelength = sum(seg.length() for seg in routing_segments)
            layer_usage = {}
            for seg in routing_segments:
                layer = seg.start.layer
                layer_usage[layer] = layer_usage.get(layer, 0) + seg.length()
            
            stats += f"""

🔌 ROUTING STATISTICS:
  • Total Segments: {len(routing_segments)}
  • Total Wirelength: {total_wirelength:.3f} μm
  • Routing Layers Used: {len(layer_usage)}"""
            
            for layer, length in sorted(layer_usage.items()):
                stats += f"\n    - {layer}: {length:.3f} μm"
        
        if vias:
            stats += f"\n  • Vias: {len(vias)}"
            
        return stats
    
    def _is_power_net(self, net_name: str) -> bool:
        """Check if net is power/ground"""
        power_names = ['vdd', 'vcc', 'vpwr', 'vss', 'gnd', 'ground', 'gndr']
        return net_name.lower() in power_names

if __name__ == "__main__":
    # Test visualization with a simple example
    from transistor_library import TransistorLibrary
    
    print("Testing transistor layout visualizer...")
    
    lib = TransistorLibrary()
    
    # Create test layout
    cell_layout = CellLayout("test_cell", 2.5)
    
    # Add test transistors
    transistors = [
        TransistorInstance('MP1', lib.get_model('pmos_std'), 
                          {'gate': 'A', 'source': 'VDD', 'drain': 'Y', 'bulk': 'VDD'}, 2.0, 1.8),
        TransistorInstance('MN1', lib.get_model('nmos_std'),
                          {'gate': 'A', 'source': 'VSS', 'drain': 'Y', 'bulk': 'VSS'}, 2.0, 0.7)
    ]
    
    for t in transistors:
        cell_layout.add_transistor(t)
    
    # Create visualizer and generate plot
    visualizer = TransistorLayoutVisualizer()
    filename = visualizer.visualize_transistor_layout(cell_layout)
    
    print(f"✅ Transistor layout visualization saved as: {filename}")