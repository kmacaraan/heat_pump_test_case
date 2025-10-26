# This class is based on the TesPy example in the documentation
# https://tespy.readthedocs.io/en/main/basics/heat_pump.html

# imports
from dataclasses import dataclass
from tespy.networks import Network
from tespy.components import (CycleCloser, Compressor, Valve, SimpleHeatExchanger)
from tespy.connections import Connection

# design parameters for the heat pump model
@dataclass
class HeatPumpDesign:
    refrigerant: str = 'R134a'

    # Heat source water parameters
    srce_fluid: str = 'water'
    srce_T_in: float = 60               # based on nominal input temperature in dataset
    srce_T_out: float = 20
    srce_P: float = 2
    srce_m: float = 2
    source_Cp: float = 4.18

    # heat sink water parameters
    sink_fluid: str = 'water'
    sink_T_in: float = 60
    sink_T_out: float = 90
    sink_P: float = 2.0
    sink_m: float = 2.0
    
    # compressor parameters
    comp_eta_is: float = 0.85           # isentropic efficiency of compressor

    # condenser parameters
    cond_out_heat: float = -1000.0      # based on nominal condenser output heat in dataset
    cond_out_T: float = 80.0
    cond_p_ratio: float = 1.0

    # evaporator parameters
    evap_out_T: float = 20.0
    evap_p_ratio: float = 1.0


# encapsulates a heat pump model using the TesPy library
class HeatPumpModel:
    """Encapsulates a heat pump model using TesPy library."""
    def __init__(self, design : HeatPumpDesign | None = None):
        # initialize the design parameters
        self.design = design or HeatPumpDesign()

        # initialize the network and default units
        self.network = Network()
        self.network.units.set_defaults(
            temperature="degC", pressure="bar", enthalpy="kJ/kg", heat="kW", power="kW"
        )
        # create heat pump components
        self.clse = CycleCloser('cycle closer')
        self.cond = SimpleHeatExchanger('condenser')
        self.evap = SimpleHeatExchanger('evaporator')
        self.expd = Valve('expansion valve')
        self.comp = Compressor('compressor')

        # create connections in the vapor-compressor cycle
        self.cl_ev = Connection(self.clse, 'out1', self.evap, 'in1', label='evap_in')
        self.ev_cp = Connection(self.evap, 'out1', self.comp, 'in1', label='comp_in')
        self.cp_co = Connection(self.comp, 'out1', self.cond, 'in1', label='cond_in')
        self.co_ex = Connection(self.cond, 'out1', self.expd, 'in1', label='expd_in')
        self.ex_cl = Connection(self.expd, 'out1', self.clse, 'in1', label='clse_in')        

        # add components and connections to the network
        self.network.add_conns(self.cl_ev, self.ev_cp, self.cp_co, self.co_ex, self.ex_cl)

        # initialize design parameters
        self.initialize_design_params()

    def initialize_design_params(self):
        """Set parameters for the heat pump model based on the design."""
        # specify refrigerant
        self.cl_ev.set_attr(fluid={self.design.refrigerant : 1})

        # specify parameters at the evaporator outlet
        self.ev_cp.set_attr(T = self.design.evap_out_T, x = 1) 
        
        # specify paramters at the condenser outlet
        self.co_ex.set_attr(T = self.design.cond_out_T, x = 0)           

        # set component specific parameters
        self.cond.set_attr(pr = self.design.cond_p_ratio, Q = self.design.cond_out_heat)
        self.evap.set_attr(pr = self.design.evap_p_ratio, Q = None)  
        self.comp.set_attr(eta_s = self.design.comp_eta_is)  


    def simulate_Q_evap_input(self, Q_evap: float):
        """Vary the evaporator heat load."""
        # remove condenser heat load and specify evaporator heat load
        self.cond.set_attr(Q = None)
        self.evap.set_attr(Q = Q_evap)

    def simulate_IS_comp_input(self, eta_is: float):
        """Vary the isentropic efficiency of the compressor."""
        self.comp.set_attr(eta_s = eta_is)

    def simulate_T_in_source(self, T_in_source: float):
        """Vary the inlet temperature of the heat source."""
        # determine delta T and new evaporator heat load
        delta_T = T_in_source - self.design.srce_T_out
        new_Q_evap = self.design.srce_m * self.design.source_Cp * delta_T
        
        # reset compressor and set new evaporator heat load
        self.comp.set_attr(eta_s = None, P = None)
        self.evap.set_attr(Q = new_Q_evap)

    def simulate_test_data(self, T_in_source: float, Q_cond: float):
        """Set test data for source inlet temperature and condenser heat output."""
        # determine delta T and new evaporator heat load
        delta_T = T_in_source - self.design.srce_T_out
        new_Q_evap = self.design.srce_m * self.design.source_Cp * delta_T
        
        # set specified condenser heat load and new evaporator heat load
        self.cond.set_attr(Q = Q_cond)
        self.evap.set_attr(Q = new_Q_evap)

        # unspecify compressor parameters to allow recalculation
        self.comp.set_attr(eta_s = None, P = None)

    def get_measurements(self):
        dec_num = 2
        return {
            "REFRIGERANT": self.design.refrigerant,                                         # refrigerant used
            "SRC_SNK_MEDIUM" : self.design.srce_fluid + " / " + self.design.sink_fluid,     # source/sink fluids
            "COP": round(abs(self.cond.Q.val / self.comp.P.val), dec_num),          # Coefficient of Performance
            "COMP_P": round(self.comp.P.val, dec_num),                              # Compressor Power
            "Q_EVAP": round(self.evap.Q.val, dec_num),                              # Heat absorbed at evaporator
            "Q_COND": round(self.cond.Q.val, dec_num),                              # Heat delivered at condenser
            "COMP_IS_ETA": round(self.comp.eta_s.val, dec_num),                     # Isentropic efficiency of compressor
            "SRCE_T_IN": round(self._determine_heat_soure_input_temp(), dec_num),   # Inlet temp of heat source fluid in evaporator
            "COMP_PR": round(self.comp.pr.val, dec_num),                            # Pressure ratio of compressor
        }

    def print_measurements(self):
        if(self.network.lin_dep):
            print("Warning: linear dependencies in the system detected.")
            return

        measurements = self.get_measurements()
        for key, value in measurements.items():
            print(f"{key} : {round(value,2)}")
        print("\n")

    def solve(self):
        self.network.set_attr(iterinfo = True)
        self.network.solve(mode='design')
        self.print_measurements()
        self.initialize_design_params()         # reset design parameters after solve

    def quiet_solve(self):
        try:
            self.network.set_attr(iterinfo = False, debug_mode = False, max_iter = 20, init_path = 'offdesign')
            self.network.solve(mode = 'design')
            measurements_dict = self.get_measurements().copy()
            self.initialize_design_params()         # reset design parameters after solve
        except Exception as e:
            return None
        return measurements_dict

    def _determine_heat_soure_input_temp(self):
        """Determine heat source input temperature based on evaporator heat load."""
        return self.evap.Q.val / (self.design.srce_m * self.design.source_Cp) + self.design.srce_T_out


# new_heatpump = HeatPumpModel()
# new_heatpump.quiet_solve()

# new_heatpump.simulate_Q_evap_input(303)
# new_heatpump.quiet_solve()

# new_heatpump.simulate_IS_comp_input(0.9)
# new_heatpump.quiet_solve()

# new_heatpump.simulate_T_in_source(70)
# new_heatpump.quiet_solve()

# new_heatpump.simulate_test_data(T_in_source=56.3, Q_cond=-999.49)
# new_heatpump.quiet_solve()


