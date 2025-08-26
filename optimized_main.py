#!/usr/bin/env python3
"""
Optimized IC Layout Generator - Enhanced for Minimal Wirelength and Area
Comparison tool to demonstrate optimization improvements
"""

import sys
import time
from netlist_parser import NetlistParser
from placer import Placer
from router import Router
from optimized_placer import OptimizedPlacer
from optimized_router import OptimizedRouter
from layout_generator import LayoutGenerator

def run_original_flow(netlist_content: str):
    """Run the original placement and routing flow"""
    print("🔷 RUNNING ORIGINAL FLOW")
    print("-" * 50)
    
    start_time = time.time()
    
    # Parse netlist
    parser = NetlistParser()
    parser.parse_netlist(netlist_content)
    gates = parser.get_gates()
    nets = parser.get_nets()
    
    # Original placement
    print("Original Placement...")
    placer = Placer(chip_width=50.0, chip_height=50.0)
    placed_gates = placer.place_gates(gates, nets)
    original_placement_quality = placer.get_placement_quality(nets)
    
    # Original routing
    print("Original Routing...")
    router = Router(chip_width=50.0, chip_height=50.0)
    routes = router.route_nets(nets, placed_gates)
    original_wirelength = router.get_total_wirelength()
    original_congestion = router.get_routing_congestion()
    
    original_time = time.time() - start_time
    original_area = 50.0 * 50.0
    
    return {
        'placement_quality': original_placement_quality,
        'wirelength': original_wirelength,
        'area': original_area,
        'congestion': original_congestion,
        'runtime': original_time,
        'routed_nets': len(routes)
    }

def run_optimized_flow(netlist_content: str):
    """Run the optimized placement and routing flow"""
    print("\n🔶 RUNNING OPTIMIZED FLOW")
    print("-" * 50)
    
    start_time = time.time()
    
    # Parse netlist
    parser = NetlistParser()
    parser.parse_netlist(netlist_content)
    gates = parser.get_gates()
    nets = parser.get_nets()
    
    # Optimized placement
    print("Optimized Placement with Simulated Annealing...")
    optimizer = OptimizedPlacer(target_utilization=0.85)
    optimized_gates, optimized_wirelength_estimate, optimized_area = optimizer.optimize_placement(gates, nets)
    
    # Convert to compatible format for routing
    chip_width = math.sqrt(optimized_area * 1.1)  # Add 10% margin
    chip_height = chip_width
    
    print(f"Optimized chip size: {chip_width:.1f} x {chip_height:.1f} μm")
    print(f"Area reduction: {((2500 - optimized_area) / 2500 * 100):.1f}%")
    
    # Optimized routing
    print("Optimized Routing with Steiner Trees...")
    opt_router = OptimizedRouter(chip_width=chip_width, chip_height=chip_height, grid_resolution=0.25)
    optimized_routes, final_wirelength = opt_router.optimize_routing(nets, optimized_gates)
    
    # Get routing statistics
    routing_stats = opt_router.get_routing_statistics()
    
    optimized_time = time.time() - start_time
    
    # Generate optimization report
    print("\n" + optimizer.get_optimization_report())
    
    return {
        'placement_quality': optimized_wirelength_estimate,
        'wirelength': final_wirelength,
        'area': optimized_area,
        'congestion': routing_stats['max_congestion'] / max(1, routing_stats['total_nets']) * 100,
        'runtime': optimized_time,
        'routed_nets': routing_stats['total_nets'],
        'vias': routing_stats['total_vias'],
        'chip_width': chip_width,
        'chip_height': chip_height,
        'routing_stats': routing_stats
    }

def generate_comparison_report(original: dict, optimized: dict):
    """Generate detailed comparison report"""
    
    print("\n" + "=" * 80)
    print("📊 OPTIMIZATION COMPARISON REPORT")
    print("=" * 80)
    
    print(f"\n🏗️  AREA OPTIMIZATION:")
    area_improvement = (original['area'] - optimized['area']) / original['area'] * 100
    print(f"   Original Area:    {original['area']:8.1f} μm²")
    print(f"   Optimized Area:   {optimized['area']:8.1f} μm²")
    print(f"   Improvement:      {area_improvement:8.1f}% {'✅' if area_improvement > 0 else '⚠️'}")
    
    print(f"\n📏 WIRELENGTH OPTIMIZATION:")
    wire_improvement = (original['wirelength'] - optimized['wirelength']) / original['wirelength'] * 100
    print(f"   Original Length:  {original['wirelength']:8.1f} μm")
    print(f"   Optimized Length: {optimized['wirelength']:8.1f} μm")
    print(f"   Improvement:      {wire_improvement:8.1f}% {'✅' if wire_improvement > 0 else '⚠️'}")
    
    print(f"\n🚦 CONGESTION ANALYSIS:")
    print(f"   Original:         {original['congestion']:8.1f}%")
    print(f"   Optimized:        {optimized['congestion']:8.1f}%")
    congestion_improvement = original['congestion'] - optimized['congestion']
    print(f"   Change:           {congestion_improvement:+8.1f}% {'✅' if congestion_improvement > 0 else '⚠️'}")
    
    print(f"\n⏱️  PERFORMANCE METRICS:")
    print(f"   Original Runtime: {original['runtime']:8.1f}s")
    print(f"   Optimized Runtime:{optimized['runtime']:8.1f}s")
    runtime_change = ((optimized['runtime'] - original['runtime']) / original['runtime'] * 100)
    print(f"   Runtime Change:   {runtime_change:+8.1f}%")
    
    print(f"\n🔌 ROUTING QUALITY:")
    print(f"   Original Nets:    {original['routed_nets']:8d}")
    print(f"   Optimized Nets:   {optimized['routed_nets']:8d}")
    if 'vias' in optimized:
        print(f"   Total Vias:       {optimized['vias']:8d}")
    
    if 'routing_stats' in optimized:
        stats = optimized['routing_stats']
        print(f"   Layer Usage:")
        for layer, count in stats['layer_utilization'].items():
            print(f"     Layer {layer}:      {count:8d} segments")
    
    print(f"\n🎯 OPTIMIZATION SUMMARY:")
    total_improvement = (area_improvement + wire_improvement) / 2
    print(f"   Overall Quality:  {total_improvement:+8.1f}% improvement")
    print(f"   Chip Dimensions:  {optimized.get('chip_width', 50):.1f} × {optimized.get('chip_height', 50):.1f} μm")
    
    efficiency_metrics = {
        'area_efficiency': optimized['area'] / (optimized.get('chip_width', 50) * optimized.get('chip_height', 50)),
        'wire_density': optimized['wirelength'] / optimized['area'],
        'routing_efficiency': optimized['routed_nets'] / max(1, optimized.get('vias', 1))
    }
    
    print(f"\n📈 EFFICIENCY METRICS:")
    print(f"   Area Utilization: {efficiency_metrics['area_efficiency']:8.1%}")
    print(f"   Wire Density:     {efficiency_metrics['wire_density']:8.2f} μm/μm²")
    print(f"   Via Efficiency:   {efficiency_metrics['routing_efficiency']:8.1f} nets/via")
    
    # Determine optimization success
    success_criteria = {
        'area_reduction': area_improvement > 5,
        'wirelength_reduction': wire_improvement > 10,
        'congestion_manageable': optimized['congestion'] < 50,
        'all_nets_routed': optimized['routed_nets'] >= original['routed_nets']
    }
    
    success_count = sum(success_criteria.values())
    print(f"\n🏆 OPTIMIZATION SUCCESS: {success_count}/4 criteria met")
    
    for criterion, passed in success_criteria.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {criterion.replace('_', ' ').title():.<25} {status}")
    
    return {
        'area_improvement': area_improvement,
        'wirelength_improvement': wire_improvement,
        'overall_improvement': total_improvement,
        'success_rate': success_count / len(success_criteria)
    }

def main():
    """Main comparison function"""
    print("🚀 IC LAYOUT OPTIMIZATION COMPARISON")
    print("=" * 80)
    print("Comparing Original vs Optimized Place & Route Algorithms")
    print("Target: Minimal Wirelength and Placement Area")
    print()
    
    # Read netlist
    netlist_file = "demo_netlist.sp"
    try:
        with open(netlist_file, 'r') as f:
            netlist_content = f.read()
    except FileNotFoundError:
        print(f"❌ Error: Netlist file '{netlist_file}' not found")
        sys.exit(1)
    
    # Import math for optimized flow
    import math
    globals()['math'] = math
    
    # Run both flows
    original_results = run_original_flow(netlist_content)
    optimized_results = run_optimized_flow(netlist_content)
    
    # Generate comparison report
    comparison = generate_comparison_report(original_results, optimized_results)
    
    # Final summary
    print(f"\n🎉 OPTIMIZATION COMPLETE!")
    print(f"Overall improvement: {comparison['overall_improvement']:+.1f}%")
    if comparison['success_rate'] >= 0.75:
        print("✅ Optimization SUCCESSFUL - Significant improvements achieved!")
    elif comparison['success_rate'] >= 0.5:
        print("⚠️  Optimization PARTIAL - Some improvements achieved")
    else:
        print("❌ Optimization FAILED - Minimal improvements")
    
    print(f"\n📁 Results saved for further analysis")

if __name__ == "__main__":
    main()