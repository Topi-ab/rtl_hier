library ieee;
use ieee.std_logic_1164.all;
use work.stream_pkg.all;

entity BridgeVhdl is
  port(
    clk_in : in std_logic;
    sreset_in : in std_logic;
    a_s : view stream_s;
    b_m : view stream_m
  );
end entity BridgeVhdl;

view LeafView of VhdlLeaf is
end view LeafView;

architecture rtl of BridgeVhdl is
begin
  u_vhdl_leaf : entity work.VhdlLeaf view LeafView
    port map (
      clk_in => clk_in,
      sreset_in => sreset_in,
      a_s => a_s,
      b_m => b_m
    );
  u_sv_leaf : entity work.SvLeaf;
end architecture rtl;
