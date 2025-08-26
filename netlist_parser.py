"""
Netlist Parser for Gate-Level Netlists
Parses SPICE-style netlist format to extract gates and connections
"""

import re
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass

@dataclass
class Gate:
    name: str
    gate_type: str
    inputs: List[str]
    outputs: List[str]
    width: float = 1.0
    height: float = 1.0

@dataclass
class Net:
    name: str
    connections: List[str]  # List of gate.port connections

class NetlistParser:
    def __init__(self):
        self.gates: Dict[str, Gate] = {}
        self.nets: Dict[str, Net] = {}
        self.primary_inputs: Set[str] = set()
        self.primary_outputs: Set[str] = set()
    
    def parse_netlist(self, netlist_content: str):
        """Parse a SPICE-style netlist"""
        lines = netlist_content.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*'):  # Skip comments and empty lines
                continue
                
            if line.startswith('.subckt'):
                self._parse_subckt(line)
            elif line.startswith('.ends'):
                continue
            elif line.upper().startswith('X'):
                self._parse_instance(line)
    
    def _parse_subckt(self, line: str):
        """Parse .subckt line to get primary I/O"""
        parts = line.split()
        if len(parts) >= 3:
            # .subckt module_name port1 port2 ...
            ports = parts[2:]
            # For demo, assume first half are inputs, second half outputs
            mid = len(ports) // 2
            self.primary_inputs.update(ports[:mid])
            self.primary_outputs.update(ports[mid:])
    
    def _parse_instance(self, line: str):
        """Parse gate instance line"""
        # Format: Xgate_name net1 net2 ... cell_type
        parts = line.split()
        if len(parts) < 3:
            return
            
        gate_name = parts[0][1:]  # Remove 'X' prefix
        cell_type = parts[-1]
        connections = parts[1:-1]
        
        # Determine inputs and outputs based on cell type
        if cell_type.upper() in ['AND2', 'NAND2', 'OR2', 'NOR2']:
            inputs = connections[:-1]
            outputs = [connections[-1]]
        elif cell_type.upper() in ['INV', 'BUF']:
            inputs = [connections[0]]
            outputs = [connections[1]]
        else:
            # Default: last connection is output
            inputs = connections[:-1]
            outputs = [connections[-1]]
        
        gate = Gate(
            name=gate_name,
            gate_type=cell_type,
            inputs=inputs,
            outputs=outputs
        )
        self.gates[gate_name] = gate
        
        # Add nets
        for net_name in connections:
            if net_name not in self.nets:
                self.nets[net_name] = Net(name=net_name, connections=[])
            self.nets[net_name].connections.append(f"{gate_name}.{net_name}")
    
    def get_gates(self) -> Dict[str, Gate]:
        return self.gates
    
    def get_nets(self) -> Dict[str, Net]:
        return self.nets
    
    def get_primary_ios(self) -> Tuple[Set[str], Set[str]]:
        return self.primary_inputs, self.primary_outputs