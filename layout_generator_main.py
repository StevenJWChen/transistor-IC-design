#!/usr/bin/env python3
"""
IC Layout Generator - Main Program
Automated Place and Route (APR) Tool for Gate-Level Netlists

This program demonstrates the complete IC design flow:
1. Parse gate-level netlist
2. Place standard cells
3. Route interconnections
4. Generate layout output
"""

import sys
import time
from netlist_parser import NetlistParser
from placer import Placer
from router import Router
from layout_generator import LayoutGenerator

def main():
    print("=== IC LAYOUT GENERATOR ===")
    print("Automated Place and Route Tool")
    print("-" * 40)
    
    # Configuration
    netlist_file = "demo_netlist.sp"
    chip_width = 50.0
    chip_height = 50.0
    
    try:
        # Step 1: Parse Netlist
        print("Step 1: Parsing netlist...")
        start_time = time.time()
        
        with open(netlist_file, 'r') as f:
            netlist_content = f.read()
        
        parser = NetlistParser()
        parser.parse_netlist(netlist_content)
        
        gates = parser.get_gates()
        nets = parser.get_nets()
        primary_inputs, primary_outputs = parser.get_primary_ios()
        
        parse_time = time.time() - start_time
        print(f"  ✓ Parsed {len(gates)} gates and {len(nets)} nets in {parse_time:.2f}s")
        print(f"  ✓ Primary inputs: {len(primary_inputs)}")
        print(f"  ✓ Primary outputs: {len(primary_outputs)}")
        
        # Step 2: Placement
        print("\nStep 2: Placing standard cells...")
        start_time = time.time()
        
        placer = Placer(chip_width, chip_height)
        placed_gates = placer.place_gates(gates, nets)
        
        placement_time = time.time() - start_time
        placement_quality = placer.get_placement_quality(nets)
        print(f"  ✓ Placed {len(placed_gates)} gates in {placement_time:.2f}s")
        print(f"  ✓ Total estimated wirelength: {placement_quality:.2f} um")
        
        # Step 3: Routing
        print("\nStep 3: Routing interconnections...")
        start_time = time.time()
        
        router = Router(chip_width, chip_height)
        routes = router.route_nets(nets, placed_gates)
        
        routing_time = time.time() - start_time
        congestion = router.get_routing_congestion()
        total_wirelength = router.get_total_wirelength()
        print(f"  ✓ Routed {len(routes)} nets in {routing_time:.2f}s")
        print(f"  ✓ Routing congestion: {congestion:.1%}")
        print(f"  ✓ Total wirelength: {total_wirelength:.2f} um")
        
        # Step 4: Generate Layout
        print("\nStep 4: Generating layout files...")
        start_time = time.time()
        
        layout_gen = LayoutGenerator(chip_width, chip_height)
        layout_data = layout_gen.generate_layout(placed_gates, routes)
        
        # Export to different formats
        layout_gen.export_to_json("output_layout.json")
        layout_gen.export_to_def("output_layout.def")
        layout_gen.export_to_gds_text("output_layout.gds")
        
        generation_time = time.time() - start_time
        print(f"  ✓ Generated layout files in {generation_time:.2f}s")
        print("  ✓ Files created:")
        print("    - output_layout.json (JSON format)")
        print("    - output_layout.def (DEF format)")
        print("    - output_layout.gds (GDS text format)")
        
        # Generate and display report
        print("\n" + "=" * 50)
        report = layout_gen.generate_layout_report()
        print(report)
        
        # Summary
        total_time = parse_time + placement_time + routing_time + generation_time
        print("\n" + "=" * 50)
        print("FLOW SUMMARY:")
        print(f"Total runtime: {total_time:.2f}s")
        print(f"  - Parsing: {parse_time:.2f}s ({parse_time/total_time:.1%})")
        print(f"  - Placement: {placement_time:.2f}s ({placement_time/total_time:.1%})")
        print(f"  - Routing: {routing_time:.2f}s ({routing_time/total_time:.1%})")
        print(f"  - Layout generation: {generation_time:.2f}s ({generation_time/total_time:.1%})")
        
        print("\n✅ Layout generation completed successfully!")
        
        # Optional: Display detailed gate information
        if len(sys.argv) > 1 and sys.argv[1] == "--verbose":
            print("\n" + "=" * 50)
            print("DETAILED GATE PLACEMENT:")
            for name, placed_gate in placed_gates.items():
                print(f"{name:15} {placed_gate.gate.gate_type:8} "
                      f"({placed_gate.x:6.2f}, {placed_gate.y:6.2f}) "
                      f"{'✓' if placed_gate.placed else '✗'}")
            
            print("\nDETAILED ROUTING:")
            for net_name, route in routes.items():
                print(f"{net_name:15} {len(route.points):3} points, "
                      f"{route.wirelength:.2f} um")
    
    except FileNotFoundError:
        print(f"❌ Error: Netlist file '{netlist_file}' not found")
        print("   Make sure the demo netlist file exists in the current directory")
        sys.exit(1)
    
    except Exception as e:
        print(f"❌ Error during layout generation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

def print_usage():
    """Print usage information"""
    print("Usage: python layout_generator_main.py [--verbose]")
    print("Options:")
    print("  --verbose    Show detailed placement and routing information")
    print("\nThis tool generates IC layout from gate-level netlist through:")
    print("1. Netlist parsing")
    print("2. Standard cell placement") 
    print("3. Interconnect routing")
    print("4. Layout file generation")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ["-h", "--help"]:
        print_usage()
    else:
        main()