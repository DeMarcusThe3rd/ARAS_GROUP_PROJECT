from output.indicator import Indicator

class Decision:
    def __init__(self, left_indicator, right_indicator):
        self.left_indicator = left_indicator
        self.right_indicator = right_indicator
        self.priority = ["FC", "BSL", "BSR", "LDL", "LDR", "TF1", "TF2", "PED" ]

    def state (self, system_state):
        display_state = None
        for sig in self.priority:
            if system_state.get(sig, False):
                display_state = sig
                break
        
        if display_state:
            if display_state == "BSL" or display_state == "LDL":
                self.left_indicator.display_signal(display_state)
            if display_state == "BSR" or display_state == "LDR":
                self.right_indicator.display_signal(display_state)
            elif display_state == "FC":
                self.left_indicator.display_signal(display_state)
                self.right_indicator.display_signal(display_state)
            else:
                self.right_indicator.display_signal(display_state)

        else: 
            self.left_indicator.pixels.fill((0, 0, 0))
            self.left_indicator.pixels.show()
            self.right_indicator.pixels.fill((0, 0, 0))
            self.right_indicator.pixels.show()