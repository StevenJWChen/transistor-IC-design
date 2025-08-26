# Quick Start Guide

Get up and running with the Transistor-Level IC Design Flow in minutes!

## 🚀 Installation

### Prerequisites
```bash
# Check Python version (3.7+ required)
python3 --version

# Install required packages
pip3 install matplotlib numpy
```

### Download
```bash
git clone https://github.com/StevenJWChen/transistor-ic-design.git
cd transistor-ic-design
```

## ⚡ Quick Demo

### Transistor-Level Flow (Recommended)
```bash
# Run complete transistor-level design flow
python3 transistor_main.py

# Expected output:
# - 18-transistor CMOS circuit processed
# - Layout: 34.9 × 2.5 μm (87.25 μm² area)
# - Visualization: transistor_layout_complete.png
# - Report: transistor_layout_summary.txt
```

### Gate-Level Flow
```bash
# Run optimized gate-level flow
python3 optimized_main.py

# Generate comparison visualization
python3 complete_optimized_visualizer.py
```

## 📊 Expected Results

### Transistor-Level Output
```
🔧 TRANSISTOR-LEVEL IC DESIGN FLOW
==================================================

📋 Step 1: Parsing transistor-level netlist...
   ✓ Parsed 18 transistors
   ✓ Found 14 nets

📍 Step 2: Transistor placement...
   ✓ Placed transistors in 34.900 × 2.5 μm cell
   ✓ Cell area: 87.250 μm²

🔌 Step 3: Transistor-level routing...
   ✓ Routing success rate: 58.3%
   ✓ Total wirelength: 43.870 μm

🎨 Step 4: Generating layout visualization...
   ✓ Layout visualization saved as: transistor_layout_complete.png

✅ Transistor-level IC design flow completed successfully!
```

## 📁 Output Files

After running, you'll find:

```
📦 Generated Files
├── transistor_layout_complete.png    # Detailed layout visualization
├── transistor_layout_summary.txt     # Technical report
├── optimization_comparison.png       # Before/after optimization
└── optimization_summary.png          # Performance metrics
```

## 🔬 Understanding the Results

### Layout Visualization
- **Pink rectangles**: PMOS transistors (upper region)
- **Green rectangles**: NMOS transistors (lower region)  
- **Blue lines**: Metal1 routing
- **Brown lines**: Polysilicon (gate connections)
- **Background regions**: N-well (pink) and P-well (blue)

### Key Metrics
- **Area Efficiency**: 96% reduction achieved
- **Wirelength**: 94% reduction from optimization
- **Device Density**: 0.21 transistors/μm²
- **Routing Success**: 58.3% for complex multi-terminal nets

## 🛠️ Custom Circuits

### Using Your Own SPICE Netlist
```bash
# Create your SPICE file (example: my_circuit.sp)
python3 transistor_main.py my_circuit.sp my_output
```

### SPICE Netlist Format
```spice
* Your circuit description
.subckt my_circuit A Y VDD VSS
MP1 Y A VDD VDD pmos_std W=2u L=0.18u
MN1 Y A VSS VSS nmos_std W=1u L=0.18u  
.ends my_circuit

.inputs A
.outputs Y
```

## 📚 Next Steps

1. **Explore Documentation**: Read [IMPLEMENTATION_DOCUMENTATION.md](IMPLEMENTATION_DOCUMENTATION.md) for technical details
2. **Modify Circuits**: Edit `demo_transistor_netlist.sp` to test different designs
3. **Customize Parameters**: Adjust transistor models in `transistor_library.py`
4. **Extend Algorithms**: Modify placement/routing algorithms for research

## ⚠️ Troubleshooting

### Common Issues

**Import Errors**:
```bash
# Install missing packages
pip3 install matplotlib numpy
```

**Font Warnings**:
```bash
# These are cosmetic warnings and don't affect functionality
# The program will still generate correct results
```

**No Display (Headless Systems)**:
```bash
# Set matplotlib backend for servers
export MPLBACKEND=Agg
python3 transistor_main.py
```

### Getting Help

- Check the [README.md](README.md) for comprehensive information
- Review [IMPLEMENTATION_DOCUMENTATION.md](IMPLEMENTATION_DOCUMENTATION.md) for technical details
- Examine demo files for example circuit formats

## 🎯 What's Happening Under the Hood

1. **Parsing**: SPICE netlist → transistor instances + connectivity
2. **Placement**: Simulated annealing optimization for minimal cost
3. **Routing**: A* pathfinding with multi-layer support
4. **Visualization**: Matplotlib rendering with accurate geometry

## 🚀 Advanced Usage

### Performance Tuning
```python
# Modify in transistor_placer.py
max_iterations = 2000      # More optimization iterations
initial_temp = 200.0       # Higher starting temperature
cooling_rate = 0.98        # Slower cooling
```

### Custom Transistor Models
```python
# Add to transistor_library.py
models['my_nmos'] = TransistorModel(
    name='my_nmos', type='nmos', 
    width=1.5, length=0.10,
    threshold_voltage=0.35, mobility=450
)
```

---

**🎉 Congratulations!** You now have a working transistor-level IC design flow. Explore the codebase and experiment with different circuits to learn more about IC design automation!