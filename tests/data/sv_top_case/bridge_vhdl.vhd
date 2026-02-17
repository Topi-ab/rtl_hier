library ieee;
use ieee.std_logic_1164.all;

entity BridgeVhdl is
end entity BridgeVhdl;

view LeafView of VhdlLeaf is
end view LeafView;

architecture rtl of BridgeVhdl is
begin
  u_vhdl_leaf : entity work.VhdlLeaf view LeafView;
  u_sv_leaf : entity work.SvLeaf;
end architecture rtl;
