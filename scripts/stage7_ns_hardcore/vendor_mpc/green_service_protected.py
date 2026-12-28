"""Prespecified green-service handoff contrast; see SPEC.md."""
from causal_eco_mpc import LocalAdvisor


class GreenServiceProtectedAdvisor(LocalAdvisor):
    """Same MPC on red/yellow; native driving on green or after local signal."""
    def native_handoff(self, signal):
        if signal is None:
            return "no_local_signal_native"
        if signal[3] in ("G", "g"):
            return "green_native"
        return None
