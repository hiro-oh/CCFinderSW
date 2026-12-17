module sample(input clk, input reset, output reg [7:0] value);
  integer i;
  always @(posedge clk) begin
    if (reset) begin
      value <= 0;
    end else begin
      for (i = 0; i < 4; i = i + 1) begin
        value <= value + i;
      end
    end
  end
endmodule
