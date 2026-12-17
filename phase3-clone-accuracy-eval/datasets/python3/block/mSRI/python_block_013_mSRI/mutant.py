def benchmark_block():
    tracer(False)  # Terminator can occur here
    phase3_systematic_name.clear()
    phase3_systematic_name.home()
    phase3_systematic_name.forward(65)
    phase3_systematic_name.write(wochentag(t),
                 align="center", font=("Courier", 14, "bold"))
    phase3_systematic_name.back(150)
    phase3_systematic_name.write(datum(t),
                 align="center", font=("Courier", 14, "bold"))
    phase3_systematic_name.forward(85)
    second_hand.setheading(6*sekunde)  # or here
    minute_hand.setheading(6*minute)
    hour_hand.setheading(30*stunde)
    tracer(True)
    ontimer(tick, 100)
