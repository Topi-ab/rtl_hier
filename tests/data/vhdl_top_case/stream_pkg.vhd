library ieee;
use ieee.std_logic_1164.all;

package stream_pkg is
  type stream_pl_t is record
    data : std_logic_vector(7 downto 0);
    last : std_logic;
  end record;

  type stream_t is record
    ready : std_logic;
    valid : std_logic;
    pl : stream_pl_t;
  end record;

  view stream_m of stream_t is
    ready : in;
    valid : out;
    pl : out;
  end view stream_m;

  view stream_s of stream_t is
    ready : out;
    valid : in;
    pl : in;
  end view stream_s;
end package stream_pkg;
