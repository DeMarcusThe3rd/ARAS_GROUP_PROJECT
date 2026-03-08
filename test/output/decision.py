from output.indicator import Indicator
import time

class Decision:
    def __init__(self, left_indicator, right_indicator, hold_time):
        self.left_indicator = left_indicator
        self.right_indicator = right_indicator
        self.priority = [
            ["FC"], 
            ["BSL", "BSR"], # Left & Right same priority level
            ["LDL", "LDR"], 
            ["TF1"], 
            ["TF2"], 
            ["PED"] 
        ]
        self.state_timers = {} # Array to keep each state timers
        self.hold_time = hold_time

    def state (self, system_state):
        t1 = time.time() # Current time
        active_sig = []  # States that has true state
        for group in self.priority:
            for sig in group:
                if system_state.get(sig, False): # If state is true
                    self.state_timers[sig] = t1 # Update time for different states
                    active_sig.append(sig)      # Add state to array
                elif sig in self.state_timers:
                    t2 = t1 - self.state_timers[sig]
                    if t2 < self.hold_time:
                        active_sig.append(sig) # Keep signal active
                    
            if active_sig: # if there is at least one true state in the group, break for loop and proceed
                break
        
        if active_sig:
            # 1. Handle Forward Collision (Highest Priority)
            if "FC" in active_sig:
                self.left_indicator.display_signal("FC")
                self.right_indicator.display_signal("FC")
                #print("[INDICATOR]: Front Collision")
                return # Exit early since this overrides everything
            
            # 2. Handle Left Signals
            if "BSL" in active_sig:
                self.left_indicator.display_signal("BSL")
                print("[INDICATOR]: Blind Spot Left")
            elif "LDL" in active_sig:
                self.left_indicator.display_signal("LDL")
                print("[INDICATOR]: Lane Deviation Left")
                
            # 3. Handle Right Signals
            if "BSR" in active_sig:
                self.right_indicator.display_signal("BSR")
                print("[INDICATOR]: Blind Spot Right")
            elif "LDR" in active_sig:
                self.right_indicator.display_signal("LDR")
                print("[INDICATOR]: Lane Deviation Right")
                
            # 4. Handle remaining general signals (TF1, TF2, PED)
            if active_sig[0] in ["TF1", "TF2", "PED"]:
                self.left_indicator.display_signal(active_sig[0])
                self.right_indicator.display_signal(active_sig[0])
                print(f"[INDICATOR]: {active_sig[0]}")

        else: 
            self.left_indicator.clear()
            self.right_indicator.clear()