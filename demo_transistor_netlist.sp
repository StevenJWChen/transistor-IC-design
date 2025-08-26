* CMOS Inverter Chain - Transistor Level Demo Netlist
* Demonstrates transistor-level place and route with complementary pairs

.subckt inverter_chain A B C D Y VDD VSS
* 4-stage inverter chain with increasing drive strength

* Stage 1: Minimum size inverter
MP1 net1 A VDD VDD pmos_min W=1.0u L=0.18u
MN1 net1 A VSS VSS nmos_min W=0.5u L=0.18u

* Stage 2: 2x drive strength
MP2 net2 net1 VDD VDD pmos_std W=2.0u L=0.18u
MN2 net2 net1 VSS VSS nmos_std W=1.0u L=0.18u

* Stage 3: 4x drive strength  
MP3 net3 net2 VDD VDD pmos_wide W=4.0u L=0.18u
MN3 net3 net2 VSS VSS nmos_wide W=2.0u L=0.18u

* Stage 4: Output buffer
MP4 Y net3 VDD VDD pmos_wide W=4.0u L=0.18u
MN4 Y net3 VSS VSS nmos_wide W=2.0u L=0.18u

* Additional test inputs (for more complex routing)
* NAND gate
MP5 net4 B VDD VDD pmos_std W=2.0u L=0.18u
MP6 net4 C VDD VDD pmos_std W=2.0u L=0.18u
MN5 net4 B net5 VSS nmos_std W=1.0u L=0.18u
MN6 net5 C VSS VSS nmos_std W=1.0u L=0.18u

* NOR gate
MP7 net6 D VDD VDD pmos_wide W=4.0u L=0.18u
MP8 net7 net4 VDD VDD pmos_std W=2.0u L=0.18u
MN7 net6 D VSS VSS nmos_std W=1.0u L=0.18u
MN8 net6 net4 VSS VSS nmos_std W=1.0u L=0.18u

* Output combination
MP9 Y net6 net7 VDD pmos_std W=2.0u L=0.18u
MN9 Y net6 VSS VSS nmos_std W=1.0u L=0.18u

.ends inverter_chain

* Top level
.inputs A B C D
.outputs Y
.global VDD VSS

* Instantiate the inverter chain
X1 A B C D Y VDD VSS inverter_chain

* Power supply connections
VDD_supply VDD 0 DC 1.8V
VSS_supply VSS 0 DC 0V

* Test stimulus
VA A 0 PULSE(0 1.8 0n 0.1n 0.1n 5n 10n)
VB B 0 PULSE(0 1.8 0n 0.1n 0.1n 10n 20n)  
VC C 0 PULSE(0 1.8 0n 0.1n 0.1n 20n 40n)
VD D 0 PULSE(0 1.8 0n 0.1n 0.1n 40n 80n)

* Simulation commands
.tran 0.1n 100n
.op
.dc VA 0 1.8 0.1
.ac dec 10 1 1G

.end