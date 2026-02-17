library ieee;
use ieee.std_logic_1164.all;
use work.stream_pkg.all;

entity VhdlLeaf2 is
  port(
    clk_in : in std_logic;
    sreset_in : in std_logic;
    a_s : view stream_s;
    b_m : view stream_m
  );
end entity VhdlLeaf2;

architecture rtl of VhdlLeaf2 is
begin
  u_sv_leaf_again : entity work.SvLeaf2;
end architecture rtl;
