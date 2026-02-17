library ieee;
use ieee.std_logic_1164.all;
use work.stream_pkg.all;

entity VhdlTop2 is
  port(
    clk_in : in std_logic;
    sreset_in : in std_logic;
    a_s : view stream_s;
    b_m : view stream_m
  );
end entity VhdlTop2;

view Leaf2View of VhdlLeaf2 is
end view Leaf2View;

architecture rtl of VhdlTop2 is
begin
  u_sv_bridge : entity work.SvBridge2;
  u_vhdl_leaf : entity work.VhdlLeaf2 view Leaf2View
    port map (
      clk_in => clk_in,
      sreset_in => sreset_in,
      a_s => a_s,
      b_m => b_m
    );
end architecture rtl;
