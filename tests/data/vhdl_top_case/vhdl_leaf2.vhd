library ieee;
use ieee.std_logic_1164.all;

entity VhdlLeaf2 is
end entity VhdlLeaf2;

architecture rtl of VhdlLeaf2 is
begin
  u_sv_leaf_again : entity work.SvLeaf2;
end architecture rtl;
