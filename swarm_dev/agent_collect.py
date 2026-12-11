"""Data collection agent: the starter's patrol, alternating colour and thermal frames."""
import importlib.util
spec = importlib.util.spec_from_file_location("starter", "/root/swarm/miner/src/submission_template/sentinel_drone_agent.py")
starter = importlib.util.module_from_spec(spec); spec.loader.exec_module(starter)

class DroneFlightController(starter.DroneFlightController):
    def reset(self):
        super().reset(); self.n = 0
    def act(self, observation):
        a = super().act(observation)
        a[5] = 1.0 if (self.n // 5) % 2 else 0.0
        self.n += 1
        return a
