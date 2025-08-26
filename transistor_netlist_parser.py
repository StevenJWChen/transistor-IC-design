#!/usr/bin/env python3
"""
Enhanced Netlist Parser for Transistor-Level Circuits
Supports SPICE-style MOSFET instances and subcircuits
"""

import re
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from transistor_library import TransistorLibrary, TransistorInstance

@dataclass
class TransistorNetlistInstance:
    """Represents a transistor instance in the netlist"""
    name: str
    model_name: str
    terminals: Dict[str, str]  # terminal_name -> net_name
    parameters: Dict[str, float] = None  # width, length, etc.
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}

@dataclass
class SubcircuitDefinition:
    """Represents a subcircuit definition"""
    name: str
    ports: List[str]
    instances: List[TransistorNetlistInstance]
    internal_nets: Set[str]

class TransistorNetlistParser:
    """Enhanced parser for transistor-level SPICE netlists"""
    
    def __init__(self):
        self.transistor_library = TransistorLibrary()
        self.subcircuits: Dict[str, SubcircuitDefinition] = {}
        self.transistors: List[TransistorNetlistInstance] = []
        self.nets: Set[str] = set()
        self.primary_inputs: Set[str] = set()
        self.primary_outputs: Set[str] = set()
        
    def parse_netlist(self, netlist_content: str) -> Dict:
        """Parse transistor-level SPICE netlist"""
        lines = self._preprocess_lines(netlist_content)
        
        current_subckt = None
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*'):
                continue
            
            # Parse subcircuit definition
            if line.lower().startswith('.subckt'):
                current_subckt = self._parse_subcircuit_header(line)
                
            elif line.lower().startswith('.ends'):
                if current_subckt:
                    self.subcircuits[current_subckt.name] = current_subckt
                    current_subckt = None
                    
            # Parse transistor instances
            elif line.startswith('M') or line.startswith('m'):
                transistor = self._parse_transistor_instance(line)
                if current_subckt:
                    current_subckt.instances.append(transistor)
                    current_subckt.internal_nets.update(transistor.terminals.values())
                else:
                    self.transistors.append(transistor)
                    self.nets.update(transistor.terminals.values())
                    
            # Parse I/O declarations
            elif line.lower().startswith('.inputs'):
                inputs = self._parse_io_declaration(line)
                self.primary_inputs.update(inputs)
                
            elif line.lower().startswith('.outputs'):
                outputs = self._parse_io_declaration(line)
                self.primary_outputs.update(outputs)
        
        # If we have subcircuits but no top-level transistors, expand the main subcircuit
        if self.subcircuits and not self.transistors:
            self._expand_main_subcircuit()
        
        # Identify power/ground nets
        self._identify_special_nets()
        
        return {
            'transistors': self.transistors,
            'nets': self.nets,
            'primary_inputs': self.primary_inputs,
            'primary_outputs': self.primary_outputs,
            'subcircuits': self.subcircuits
        }
    
    def _preprocess_lines(self, content: str) -> List[str]:
        """Preprocess netlist content - handle line continuations"""
        lines = content.split('\n')
        processed = []
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Handle line continuations (+ at start of next line)
            while i + 1 < len(lines) and lines[i + 1].strip().startswith('+'):
                i += 1
                line += ' ' + lines[i].strip()[1:]  # Remove the '+' character
            
            processed.append(line)
            i += 1
            
        return processed
    
    def _parse_subcircuit_header(self, line: str) -> SubcircuitDefinition:
        """Parse .subckt header line"""
        parts = line.split()
        subckt_name = parts[1]
        ports = parts[2:]  # All remaining parts are port names
        
        return SubcircuitDefinition(
            name=subckt_name,
            ports=ports,
            instances=[],
            internal_nets=set()
        )
    
    def _parse_transistor_instance(self, line: str) -> TransistorNetlistInstance:
        """Parse MOSFET instance line"""
        # Example: M1 net_drain net_gate net_source net_bulk nmos_std W=1u L=0.18u
        parts = line.split()
        
        if len(parts) < 5:
            raise ValueError(f"Invalid transistor line: {line}")
        
        name = parts[0]
        
        # Standard MOSFET terminals: drain, gate, source, bulk
        terminals = {
            'drain': parts[1],
            'gate': parts[2], 
            'source': parts[3],
            'bulk': parts[4]
        }
        
        model_name = parts[5] if len(parts) > 5 else 'nmos_std'
        
        # Parse parameters (W=1u L=0.18u etc.)
        parameters = {}
        for part in parts[6:]:
            if '=' in part:
                key, value = part.split('=', 1)
                parameters[key.lower()] = self._parse_spice_value(value)
        
        return TransistorNetlistInstance(
            name=name,
            model_name=model_name,
            terminals=terminals,
            parameters=parameters
        )
    
    def _parse_io_declaration(self, line: str) -> List[str]:
        """Parse .inputs or .outputs declaration"""
        parts = line.split()[1:]  # Skip the .inputs/.outputs keyword
        return parts
    
    def _parse_spice_value(self, value_str: str) -> float:
        """Parse SPICE value with units (1u, 0.18u, 1.8, etc.)"""
        value_str = value_str.lower().strip()
        
        # Handle scientific notation
        if 'e' in value_str:
            return float(value_str)
        
        # Handle unit suffixes
        multipliers = {
            'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6,
            'm': 1e-3, 'k': 1e3, 'meg': 1e6, 'g': 1e9
        }
        
        for suffix, mult in multipliers.items():
            if value_str.endswith(suffix):
                numeric_part = value_str[:-len(suffix)]
                return float(numeric_part) * mult
        
        # No suffix, just a number
        return float(value_str)
    
    def _expand_main_subcircuit(self):
        """Expand the main subcircuit into top-level transistors"""
        if not self.subcircuits:
            return
            
        # Find the main subcircuit (usually the last one defined)
        main_subckt = list(self.subcircuits.values())[-1]
        
        # Copy instances to top level
        self.transistors = main_subckt.instances.copy()
        self.nets = main_subckt.internal_nets.copy()
        
        # Map subcircuit ports to primary I/O
        for port in main_subckt.ports:
            if port.lower() in ['vdd', 'vcc', 'vss', 'gnd', 'ground']:
                continue  # Skip power/ground
            elif port.lower().startswith('in') or port.lower().endswith('_in'):
                self.primary_inputs.add(port)
            elif port.lower().startswith('out') or port.lower().endswith('_out'):
                self.primary_outputs.add(port)
            else:
                # Guess based on usage patterns
                self.primary_inputs.add(port)
    
    def _identify_special_nets(self):
        """Identify power and ground nets"""
        power_patterns = ['vdd', 'vcc', 'vpwr', 'avdd', 'dvdd']
        ground_patterns = ['vss', 'gnd', 'ground', 'gndr', 'avss', 'dvss']
        
        for net in list(self.nets):
            net_lower = net.lower()
            if any(pattern in net_lower for pattern in power_patterns + ground_patterns):
                # Remove from regular nets, they're handled specially
                if net in self.primary_inputs:
                    self.primary_inputs.remove(net)
                if net in self.primary_outputs:
                    self.primary_outputs.remove(net)
    
    def create_transistor_instances(self) -> List[TransistorInstance]:
        """Convert parsed transistors to TransistorInstance objects"""
        instances = []
        
        for transistor_def in self.transistors:
            # Get the base model or create a custom one
            try:
                model = self.transistor_library.get_model(transistor_def.model_name)
            except ValueError:
                # Create custom model based on parameters
                model = self._create_custom_model(transistor_def)
            
            instance = TransistorInstance(
                name=transistor_def.name,
                model=model,
                connections=transistor_def.terminals
            )
            instances.append(instance)
        
        return instances
    
    def _create_custom_model(self, transistor_def: TransistorNetlistInstance):
        """Create custom transistor model from parameters"""
        from transistor_library import TransistorModel
        
        # Determine transistor type from model name
        model_name = transistor_def.model_name.lower()
        if 'pmos' in model_name or model_name.startswith('p'):
            transistor_type = 'pmos'
            vth = -0.4
            mobility = 150
        else:
            transistor_type = 'nmos'
            vth = 0.4
            mobility = 400
        
        # Extract width and length from parameters
        width = transistor_def.parameters.get('w', 1.0e-6) * 1e6  # Convert to μm
        length = transistor_def.parameters.get('l', 0.18e-6) * 1e6  # Convert to μm
        
        return TransistorModel(
            name=transistor_def.model_name,
            type=transistor_type,
            width=width,
            length=length,
            threshold_voltage=vth,
            mobility=mobility,
            gate_capacitance=8.5
        )

if __name__ == "__main__":
    # Test with a simple inverter netlist
    test_netlist = """
    * Simple CMOS Inverter
    .subckt inverter A Y VDD VSS
    MP1 Y A VDD VDD pmos_std W=2u L=0.18u
    MN1 Y A VSS VSS nmos_std W=1u L=0.18u
    .ends inverter
    
    .inputs A
    .outputs Y
    """
    
    parser = TransistorNetlistParser()
    result = parser.parse_netlist(test_netlist)
    
    print("Parsed transistor-level netlist:")
    print(f"  Transistors: {len(result['transistors'])}")
    print(f"  Nets: {len(result['nets'])}")
    print(f"  Primary inputs: {result['primary_inputs']}")
    print(f"  Primary outputs: {result['primary_outputs']}")
    
    # Test transistor instance creation
    instances = parser.create_transistor_instances()
    print(f"\nCreated {len(instances)} transistor instances:")
    for inst in instances:
        print(f"  {inst.name}: {inst.model.type.upper()} W={inst.model.width}μm L={inst.model.length}μm")
        print(f"    Connections: {inst.connections}")
    
    print("✅ Transistor netlist parser test complete!")