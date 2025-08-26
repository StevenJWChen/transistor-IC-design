* Demo Gate-Level Netlist
* Simple 4-bit adder circuit
.subckt adder4bit A0 A1 A2 A3 B0 B1 B2 B3 CIN S0 S1 S2 S3 COUT

* Full adder bit 0
Xfa0_xor1 A0 B0 net_xor0 XOR2
Xfa0_and1 A0 B0 net_and0 AND2
Xfa0_xor2 net_xor0 CIN S0 XOR2
Xfa0_and2 net_xor0 CIN net_and1 AND2
Xfa0_or1 net_and0 net_and1 C0 OR2

* Full adder bit 1
Xfa1_xor1 A1 B1 net_xor1 XOR2
Xfa1_and1 A1 B1 net_and2 AND2
Xfa1_xor2 net_xor1 C0 S1 XOR2
Xfa1_and2 net_xor1 C0 net_and3 AND2
Xfa1_or1 net_and2 net_and3 C1 OR2

* Full adder bit 2
Xfa2_xor1 A2 B2 net_xor2 XOR2
Xfa2_and1 A2 B2 net_and4 AND2
Xfa2_xor2 net_xor2 C1 S2 XOR2
Xfa2_and2 net_xor2 C1 net_and5 AND2
Xfa2_or1 net_and4 net_and5 C2 OR2

* Full adder bit 3
Xfa3_xor1 A3 B3 net_xor3 XOR2
Xfa3_and1 A3 B3 net_and6 AND2
Xfa3_xor2 net_xor3 C2 S3 XOR2
Xfa3_and2 net_xor3 C2 net_and7 AND2
Xfa3_or1 net_and6 net_and7 COUT OR2

.ends