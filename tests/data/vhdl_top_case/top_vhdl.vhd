library ieee;
use ieee.std_logic_1164.all;

entity VhdlTop2 is
end entity VhdlTop2;

view Leaf2View of VhdlLeaf2 is
end view Leaf2View;

architecture rtl of VhdlTop2 is
begin
  u_sv_bridge : entity work.SvBridge2;
  u_vhdl_leaf : entity work.VhdlLeaf2 view Leaf2View;
end architecture rtl;
