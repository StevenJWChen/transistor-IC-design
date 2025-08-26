#!/usr/bin/env python3
"""
Transistor Library - Defines MOSFET devices and their physical properties
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple
import math

@dataclass
class TransistorModel:
    """Physical model for a transistor"""
    name: str
    type: str  # 'nmos' or 'pmos'
    width: float  # μm
    length: float  # μm
    threshold_voltage: float  # V
    mobility: float  # cm²/V·s
    gate_capacitance: float  # fF/μm²
    
    def get_physical_dimensions(self) -> Tuple[float, float]:
        """Get physical layout dimensions (width, height) in μm"""
        # Add spacing for contacts and diffusion
        layout_width = self.width + 0.4  # 0.2μm on each side for contacts
        layout_height = self.length + 0.6  # 0.3μm on each side for poly extension
        return layout_width, layout_height
    
    def get_terminal_positions(self, x: float, y: float) -> Dict[str, Tuple[float, float]]:
        """Get terminal positions relative to transistor center"""
        w, h = self.get_physical_dimensions()
        
        if self.type == 'nmos':
            # NMOS: source/drain on sides, gate on top, bulk on bottom
            return {
                'gate': (x, y + h/2 + 0.1),
                'source': (x - w/2 - 0.1, y),
                'drain': (x + w/2 + 0.1, y),
                'bulk': (x, y - h/2 - 0.1)
            }
        else:  # pmos
            # PMOS: source/drain on sides, gate on bottom, bulk on top
            return {
                'gate': (x, y - h/2 - 0.1),
                'source': (x - w/2 - 0.1, y),
                'drain': (x + w/2 + 0.1, y),
                'bulk': (x, y + h/2 + 0.1)
            }

class TransistorLibrary:
    """Library of standard transistor models"""
    
    def __init__(self):
        self.models = self._create_standard_models()
    
    def _create_standard_models(self) -> Dict[str, TransistorModel]:
        """Create standard transistor models"""
        models = {}
        
        # Standard NMOS devices
        models['nmos_min'] = TransistorModel(
            name='nmos_min', type='nmos', width=0.5, length=0.18,
            threshold_voltage=0.4, mobility=400, gate_capacitance=8.5
        )
        models['nmos_std'] = TransistorModel(
            name='nmos_std', type='nmos', width=1.0, length=0.18,
            threshold_voltage=0.4, mobility=400, gate_capacitance=8.5
        )
        models['nmos_wide'] = TransistorModel(
            name='nmos_wide', type='nmos', width=2.0, length=0.18,
            threshold_voltage=0.4, mobility=400, gate_capacitance=8.5
        )
        
        # Standard PMOS devices
        models['pmos_min'] = TransistorModel(
            name='pmos_min', type='pmos', width=1.0, length=0.18,
            threshold_voltage=-0.4, mobility=150, gate_capacitance=8.5
        )
        models['pmos_std'] = TransistorModel(
            name='pmos_std', type='pmos', width=2.0, length=0.18,
            threshold_voltage=-0.4, mobility=150, gate_capacitance=8.5
        )
        models['pmos_wide'] = TransistorModel(
            name='pmos_wide', type='pmos', width=4.0, length=0.18,
            threshold_voltage=-0.4, mobility=150, gate_capacitance=8.5
        )
        
        return models
    
    def get_model(self, model_name: str) -> TransistorModel:
        """Get transistor model by name"""
        if model_name not in self.models:
            raise ValueError(f"Transistor model '{model_name}' not found")
        return self.models[model_name]
    
    def list_models(self) -> List[str]:
        """List all available transistor models"""
        return list(self.models.keys())

@dataclass
class TransistorInstance:
    """Instance of a transistor in the circuit"""
    name: str
    model: TransistorModel
    connections: Dict[str, str]  # terminal -> net name
    x: float = 0.0
    y: float = 0.0
    
    def get_terminal_positions(self) -> Dict[str, Tuple[float, float]]:
        """Get absolute terminal positions"""
        return self.model.get_terminal_positions(self.x, self.y)
    
    def get_bounding_box(self) -> Tuple[float, float, float, float]:
        """Get bounding box (x_min, y_min, x_max, y_max)"""
        w, h = self.model.get_physical_dimensions()
        return (self.x - w/2, self.y - h/2, self.x + w/2, self.y + h/2)

class PowerRail:
    """Power supply rail definition"""
    
    def __init__(self, name: str, voltage: float, layer: str, position: float):
        self.name = name  # 'VDD', 'VSS', 'GND'
        self.voltage = voltage  # Supply voltage
        self.layer = layer  # Metal layer for rail
        self.position = position  # Y-position of rail
        self.width = 0.5  # Rail width in μm
    
    def get_connection_point(self, x: float) -> Tuple[float, float]:
        """Get connection point at given x coordinate"""
        return (x, self.position)

class CellLayout:
    """Standard cell layout template"""
    
    def __init__(self, name: str, height: float = 2.5):
        self.name = name
        self.height = height  # Standard cell height
        self.transistors: List[TransistorInstance] = []
        self.power_rails: List[PowerRail] = []
        
        # Create standard power rails
        self.power_rails = [
            PowerRail('VDD', 1.8, 'metal1', height - 0.25),  # Top rail
            PowerRail('VSS', 0.0, 'metal1', 0.25)            # Bottom rail
        ]
    
    def add_transistor(self, transistor: TransistorInstance):
        """Add transistor to cell layout"""
        self.transistors.append(transistor)
    
    def get_cell_width(self) -> float:
        """Calculate total cell width based on transistor placement"""
        if not self.transistors:
            return 1.0
        
        min_x = min(t.get_bounding_box()[0] for t in self.transistors)
        max_x = max(t.get_bounding_box()[2] for t in self.transistors)
        return max_x - min_x + 0.5  # Add margin
    
    def auto_place_transistors(self):
        """Automatically place transistors in complementary pairs"""
        nmos_transistors = [t for t in self.transistors if t.model.type == 'nmos']
        pmos_transistors = [t for t in self.transistors if t.model.type == 'pmos']
        
        # Place PMOS transistors in upper half
        pmos_y = self.height * 0.75
        for i, pmos in enumerate(pmos_transistors):
            pmos.x = 1.0 + i * 1.5
            pmos.y = pmos_y
        
        # Place NMOS transistors in lower half
        nmos_y = self.height * 0.25
        for i, nmos in enumerate(nmos_transistors):
            nmos.x = 1.0 + i * 1.5
            nmos.y = nmos_y

if __name__ == "__main__":
    # Test transistor library
    lib = TransistorLibrary()
    print("Available transistor models:")
    for model_name in lib.list_models():
        model = lib.get_model(model_name)
        w, h = model.get_physical_dimensions()
        print(f"  {model_name}: {model.type.upper()} W={model.width}μm L={model.length}μm (Layout: {w:.2f}×{h:.2f}μm)")
    
    # Test transistor instance
    print("\nTesting transistor instance:")
    nmos = lib.get_model('nmos_std')
    transistor = TransistorInstance('M1', nmos, {'gate': 'A', 'source': 'VSS', 'drain': 'Y', 'bulk': 'VSS'}, 5.0, 2.0)
    
    terminals = transistor.get_terminal_positions()
    print(f"Transistor M1 at ({transistor.x}, {transistor.y}):")
    for terminal, pos in terminals.items():
        print(f"  {terminal}: ({pos[0]:.2f}, {pos[1]:.2f})")
    
    print("✅ Transistor library test complete!")