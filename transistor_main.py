#!/usr/bin/env python3
"""
Transistor-Level IC Design Flow - Main Program
Complete automated place and route system for MOSFET circuits
"""

import sys
from transistor_netlist_parser import TransistorNetlistParser
from transistor_placer import TransistorPlacer  
from transistor_router import TransistorRouter
from transistor_visualizer import TransistorLayoutVisualizer

def run_transistor_flow(netlist_file: str, output_prefix: str = "transistor_layout"):
    """Run complete transistor-level place and route flow"""
    
    print("🔧 TRANSISTOR-LEVEL IC DESIGN FLOW")
    print("=" * 50)
    
    # Step 1: Parse netlist
    print("\n📋 Step 1: Parsing transistor-level netlist...")
    parser = TransistorNetlistParser()
    
    try:
        with open(netlist_file, 'r') as f:
            netlist_content = f.read()
    except FileNotFoundError:
        print(f"❌ Error: Netlist file '{netlist_file}' not found")
        return False
    
    parsed_data = parser.parse_netlist(netlist_content)
    transistor_instances = parser.create_transistor_instances()
    
    print(f"   ✓ Parsed {len(transistor_instances)} transistors")
    print(f"   ✓ Found {len(parsed_data['nets'])} nets")
    print(f"   ✓ Primary inputs: {parsed_data['primary_inputs']}")
    print(f"   ✓ Primary outputs: {parsed_data['primary_outputs']}")
    
    if not transistor_instances:
        print("❌ Error: No transistors found in netlist")
        return False
    
    # Step 2: Transistor placement
    print("\n📍 Step 2: Transistor placement...")
    placer = TransistorPlacer(cell_height=2.5)
    cell_layout = placer.place_transistors(transistor_instances, parsed_data['nets'])
    
    print(f"   ✓ Placed transistors in {cell_layout.get_cell_width():.3f} × {cell_layout.height:.1f} μm cell")
    print(f"   ✓ Cell area: {cell_layout.get_cell_width() * cell_layout.height:.3f} μm²")
    
    # Print placement summary
    nmos_count = sum(1 for t in cell_layout.transistors if t.model.type == 'nmos')
    pmos_count = sum(1 for t in cell_layout.transistors if t.model.type == 'pmos')
    print(f"   ✓ Device count: {nmos_count} NMOS, {pmos_count} PMOS")
    
    # Step 3: Routing
    print("\n🔌 Step 3: Transistor-level routing...")
    router = TransistorRouter(cell_layout)
    routing_result = router.route_all_nets(cell_layout.transistors)
    
    print(f"   ✓ Routing success rate: {routing_result['success_rate']:.1f}%")
    print(f"   ✓ Total wirelength: {routing_result['total_wirelength']:.3f} μm")
    print(f"   ✓ Routed {len(routing_result['routed_segments'])} segments")
    print(f"   ✓ Created {len(routing_result['vias'])} vias")
    
    # Step 4: Layout visualization
    print("\n🎨 Step 4: Generating layout visualization...")
    visualizer = TransistorLayoutVisualizer()
    
    # Generate comprehensive layout view
    layout_filename = f"{output_prefix}_complete.png"
    visualizer.visualize_transistor_layout(
        cell_layout, 
        routing_result['routed_segments'],
        routing_result['vias'],
        layout_filename
    )
    
    print(f"   ✓ Layout visualization saved as: {layout_filename}")
    
    # Step 5: Generate summary report
    print("\n📊 Step 5: Generating summary report...")
    _generate_summary_report(cell_layout, routing_result, transistor_instances, output_prefix)
    
    # Final results
    print("\n🎯 TRANSISTOR-LEVEL FLOW COMPLETE!")
    print("=" * 50)
    print(f"📐 Final Layout: {cell_layout.get_cell_width():.3f} × {cell_layout.height:.1f} μm")
    print(f"📊 Total Area: {cell_layout.get_cell_width() * cell_layout.height:.3f} μm²") 
    print(f"🔧 Devices: {len(transistor_instances)} transistors ({nmos_count} NMOS + {pmos_count} PMOS)")
    print(f"🔌 Routing: {routing_result['total_wirelength']:.3f} μm wirelength, {routing_result['success_rate']:.1f}% success")
    print(f"📁 Output files:")
    print(f"   • {layout_filename} (complete layout visualization)")
    print(f"   • {output_prefix}_summary.txt (detailed report)")
    
    return True

def _generate_summary_report(cell_layout, routing_result, transistor_instances, output_prefix):
    """Generate detailed summary report"""
    
    report_filename = f"{output_prefix}_summary.txt"
    
    with open(report_filename, 'w') as f:
        f.write("TRANSISTOR-LEVEL IC LAYOUT SUMMARY REPORT\n")
        f.write("=" * 60 + "\n\n")
        
        # Layout statistics  
        f.write("PHYSICAL LAYOUT\n")
        f.write("-" * 20 + "\n")
        f.write(f"Cell Width:     {cell_layout.get_cell_width():.3f} μm\n")
        f.write(f"Cell Height:    {cell_layout.height:.1f} μm\n")
        f.write(f"Total Area:     {cell_layout.get_cell_width() * cell_layout.height:.3f} μm²\n")
        f.write(f"Aspect Ratio:   {cell_layout.get_cell_width() / cell_layout.height:.2f}:1\n\n")
        
        # Device statistics
        nmos_transistors = [t for t in transistor_instances if t.model.type == 'nmos']
        pmos_transistors = [t for t in transistor_instances if t.model.type == 'pmos']
        
        f.write("DEVICE STATISTICS\n")
        f.write("-" * 20 + "\n")
        f.write(f"Total Transistors:    {len(transistor_instances)}\n")
        f.write(f"NMOS Transistors:     {len(nmos_transistors)}\n")
        f.write(f"PMOS Transistors:     {len(pmos_transistors)}\n")
        f.write(f"Complementary Pairs:  {min(len(nmos_transistors), len(pmos_transistors))}\n\n")
        
        # Transistor details
        f.write("TRANSISTOR DETAILS\n")
        f.write("-" * 20 + "\n")
        for transistor in sorted(transistor_instances, key=lambda t: t.name):
            f.write(f"{transistor.name}: {transistor.model.type.upper()}")
            f.write(f" W={transistor.model.width:.1f}μm L={transistor.model.length:.2f}μm")
            f.write(f" @ ({transistor.x:.3f}, {transistor.y:.3f})\n")
            
            # Connection details
            for terminal, net in transistor.connections.items():
                f.write(f"  {terminal} -> {net}\n")
        f.write("\n")
        
        # Routing statistics
        f.write("ROUTING STATISTICS\n")
        f.write("-" * 20 + "\n")
        f.write(f"Success Rate:      {routing_result['success_rate']:.1f}%\n")
        f.write(f"Total Wirelength:  {routing_result['total_wirelength']:.3f} μm\n")
        f.write(f"Routing Segments:  {len(routing_result['routed_segments'])}\n")
        f.write(f"Via Count:         {len(routing_result['vias'])}\n")
        f.write(f"Nets Routed:       {routing_result['net_count']}\n\n")
        
        # Layer usage analysis
        if routing_result['routed_segments']:
            layer_usage = {}
            for seg in routing_result['routed_segments']:
                layer = seg.start.layer
                layer_usage[layer] = layer_usage.get(layer, 0) + seg.length()
            
            f.write("ROUTING LAYER USAGE\n")
            f.write("-" * 20 + "\n")
            for layer, length in sorted(layer_usage.items()):
                percentage = (length / routing_result['total_wirelength']) * 100
                f.write(f"{layer:>8s}: {length:>8.3f} μm ({percentage:>5.1f}%)\n")
            f.write("\n")
        
        # Via analysis
        if routing_result['vias']:
            via_types = {}
            for via in routing_result['vias']:
                via_type = f"{via.bottom_layer}-{via.top_layer}"
                via_types[via_type] = via_types.get(via_type, 0) + 1
            
            f.write("VIA USAGE\n")
            f.write("-" * 20 + "\n")
            for via_type, count in sorted(via_types.items()):
                f.write(f"{via_type:>12s}: {count:>3d} vias\n")
            f.write("\n")
        
        # Design quality metrics
        transistor_density = len(transistor_instances) / (cell_layout.get_cell_width() * cell_layout.height)
        avg_wirelength = routing_result['total_wirelength'] / max(1, routing_result['net_count'])
        
        f.write("DESIGN QUALITY METRICS\n")
        f.write("-" * 20 + "\n")
        f.write(f"Transistor Density:   {transistor_density:.2f} devices/μm²\n")
        f.write(f"Average Wirelength:   {avg_wirelength:.3f} μm/net\n")
        f.write(f"Routing Efficiency:   {routing_result['success_rate']:.1f}%\n")
        
        power_nets = len([s for s in routing_result['routed_segments'] 
                         if s.net_name.lower() in ['vdd', 'vss', 'vcc', 'gnd']])
        signal_segments = len(routing_result['routed_segments']) - power_nets
        f.write(f"Signal/Power Ratio:   {signal_segments}/{power_nets}\n")
    
    print(f"   ✓ Detailed report saved as: {report_filename}")

def main():
    """Main function"""
    
    if len(sys.argv) < 2:
        netlist_file = "demo_transistor_netlist.sp"  # Default demo
        print(f"Using default demo netlist: {netlist_file}")
    else:
        netlist_file = sys.argv[1]
    
    output_prefix = "transistor_layout"
    if len(sys.argv) >= 3:
        output_prefix = sys.argv[2]
    
    success = run_transistor_flow(netlist_file, output_prefix)
    
    if success:
        print("\n✅ Transistor-level IC design flow completed successfully!")
    else:
        print("\n❌ Transistor-level IC design flow failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()