library ieee;
use ieee.std_logic_1164.all;
use work.stream_pkg.all;

entity VhdlLeaf is
  port(
    clk_in : in std_logic;
    sreset_in : in std_logic;
    a_s : view stream_s;
    b_m : view stream_m
  );
end entity VhdlLeaf;

architecture rtl of VhdlLeaf is
begin
end architecture rtl;
