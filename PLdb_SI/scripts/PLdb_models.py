# As of 23/07/2025

from sqlmodel import Field, SQLModel, create_engine

from typing import Optional

# Main table for candidate porous liquids
class CandidatePorousLiquid(SQLModel, table=True):
    pl_id: Optional[int] = Field(primary_key=True)
    porous: Optional[bool] = None
    porous_liquid_type_id: Optional[int] = Field(foreign_key="porousliquidtype.porous_liquid_type_id")
    porous_liquid_class_id: Optional[int] = Field(foreign_key="porousliquidclass.porous_liquid_class_id")
    porous_component_id: Optional[int] = Field(foreign_key="porouscomponent.porous_component_id")
    solvent_id: Optional[int] = Field(foreign_key="solvent.solvent_id")

# Lookup table for porous liquid types
class PorousLiquidType(SQLModel, table=True):
    porous_liquid_type_id: int = Field(primary_key=True)
    porous_liquid_type_name: int # Type I - Type IV

class PorousLiquidClass(SQLModel, table=True):
    porous_liquid_class_id: int = Field(primary_key=True)
    porous_liquid_class_name: str # neat, solution, dispersion

class PorousComponentType(SQLModel, table=True):
    porous_component_type_id: int = Field(primary_key=True)
    porous_component_type_name: str # POC, MOC, cage, MOF, other, cyclodextrin, ...

class Solvent(SQLModel, table=True):
    solvent_id: int = Field(primary_key=True)
    formula: Optional[str] = None
    SMILES: Optional[str] = None
    charge: Optional[int] = None
    name: str = None
    boiling_point_value: Optional[float] = None
    boiling_point_unit: Optional[str] = None
    viscosity_value: Optional[float] = None
    viscosity_unit: Optional[str] = None
    density_value: Optional[float] = None
    density_unit: Optional[str] = None

class PorousComponent(SQLModel, table=True):
    porous_component_id: int = Field(primary_key=True)
    porous_component_name: Optional[str] = None
    porous_component_type: Optional[int] = Field(foreign_key="porouscomponenttype.porous_component_type_id")
    topology: Optional[str] = None
    morphology: Optional[str] = None

class MOFProperties(SQLModel, table=True):
    MOF_properties_id: Optional[int] = Field(primary_key=True)
    porous_component_id: int = Field(foreign_key="porouscomponent.porous_component_id", unique=True)
    MOFid: Optional[str] = None
    MOFkey: Optional[str] = None

class PoreSize(SQLModel, table=True):
    pore_size_id: Optional[int] = Field(primary_key=True)
    porous_component_id: int = Field(foreign_key="porouscomponent.porous_component_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    pore_diameter_value: Optional[float] = None
    pore_diameter_unit: Optional[str] = None
    pore_volume_value: Optional[float] = None
    pore_volume_unit: Optional[str] = None

class ParticleSize(SQLModel, table=True):
    particle_size_id: Optional[int] = Field(primary_key=True)
    porous_component_id: int = Field(foreign_key="porouscomponent.porous_component_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    particle_diameter_value: Optional[float] = None
    particle_diameter_unit: Optional[str] = None
    analytical_method_id: Optional[int] = Field(foreign_key="analyticalmethod.analytical_method_id")

class WindowDiameter(SQLModel, table=True):
    window_diameter_id: Optional[int] = Field(primary_key=True)
    porous_component_id: int = Field(foreign_key="porouscomponent.porous_component_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    window_diameter_value: Optional[float] = None
    window_diameter_unit: Optional[str] = None

class Reference(SQLModel, table=True):
    reference_id: Optional[int] = Field(primary_key=True)
    DOI: Optional[str] = None
    title: Optional[str] = None
    journal: Optional[str] = None
    year: Optional[int] = None
    volume: Optional[int] = None
    issue: Optional[int] = None
    pages: Optional[str] = None

class Author(SQLModel, table=True):
    author_id: Optional[int] = Field(primary_key=True)
    author_name: Optional[str] = None
    semantic_scholar_id: Optional[int] = None
    ORCID: Optional[str] = None
    ResearcherID: Optional[str] = None

class AuthorReference(SQLModel, table=True):
    author_reference_id: Optional[int] = Field(primary_key=True)
    author_id: int = Field(foreign_key="author.author_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    author_position: Optional[int] = None

class CandidatePorousLiquidReference(SQLModel, table=True):
    pl_reference_id: Optional[int] = Field(primary_key=True)
    pl_id: int = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")

class PorousComponentReference(SQLModel, table=True):
    porous_component_reference_id: Optional[int] = Field(primary_key=True)
    porous_component_id: int = Field(foreign_key="porouscomponent.porous_component_id")
    reference_id: int = Field(foreign_key="reference.reference_id")

class Synthesis(SQLModel, table=True):
    synthesis_id: Optional[int] = Field(primary_key=True)
    pl_id: Optional[int] = Field(foreign_key="candidateporousliquid.pl_id")
    porous_component_id: Optional[int] = Field(foreign_key="porouscomponent.porous_component_id")
    duration_value: Optional[float] = None
    duration_unit: Optional[str] = None
    comment: Optional[str] = None
    temperature_value: Optional[float] = None
    temperature_unit: Optional[str] = None
    pressure_value: Optional[float] = None
    pressure_unit: Optional[str] = None
    reference_id: int = Field(foreign_key="reference.reference_id")

class Reactant(SQLModel, table=True):
    reactant_id: Optional[int] = Field(primary_key=True)
    reactant_name: Optional[str] = None
    reactant_SMILES: Optional[str] = None
    reactant_formula: Optional[str] = None

class Catalyst(SQLModel, table=True):
    catalyst_id: Optional[int] = Field(primary_key=True)
    catalyst_name: Optional[str] = None
    catalyst_SMILES: Optional[str] = None
    catalyst_formula: Optional[str] = None

class SynthesisSolvent(SQLModel, table=True):
    synthesis_solvent_id: Optional[int] = Field(primary_key=True)
    synthesis_id: Optional[int] = Field(foreign_key="synthesis.synthesis_id")
    solvent_id: Optional[int] = Field(foreign_key="solvent.solvent_id")
    solvent_amount_value: Optional[float] = None
    solvent_amount_unit: Optional[str] = None

class SynthesisReactant(SQLModel, table=True):
    synthesis_reactant_id: Optional[int] = Field(primary_key=True)
    synthesis_id: Optional[int] = Field(foreign_key="synthesis.synthesis_id")
    reactant_id: Optional[int] = Field(foreign_key="reactant.reactant_id")
    reactant_amount_value: Optional[float] = None
    reactant_amount_unit: Optional[str] = None

class SynthesisCatalyst(SQLModel, table=True):
    synthesis_catalyst_id: Optional[int] = Field(primary_key=True)
    synthesis_id: Optional[int] = Field(foreign_key="synthesis.synthesis_id")
    catalyst_id: Optional[int] = Field(foreign_key="catalyst.catalyst_id")
    catalyst_amount_value: Optional[float] = None
    catalyst_amount_unit: Optional[str] = None

class Gas(SQLModel, table=True):
    gas_id: Optional[int] = Field(primary_key=True)
    formula: Optional[str] = None
    gas_name: Optional[str] = None
    SMILES: Optional[str] = None

class GasUptake(SQLModel, table=True):
    gas_uptake_id: Optional[int] = Field(primary_key=True)
    pl_id: Optional[int] = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    gas_id: int = Field(foreign_key="gas.gas_id")
    gas_uptake_value: Optional[float] = None
    gas_uptake_unit: Optional[str] = None
    experimental: Optional[bool] = None
    pressure_value: Optional[float] = None
    pressure_unit: Optional[str] = None
    temperature_value: Optional[float] = None
    temperature_unit: Optional[str] = None
    concentration_value: Optional[float] = None # rename to pl_concentration_value for clarity?
    concentration_unit: Optional[str] = None # rename to pl_concentration_unit for clarity?

# Further work could classify candidate porous liquids as porous or not by comparing gas uptake 
# For type II and III PLs, compare gas uptake to that of the corresponding neat solvent
# For type I and IV PLs, see if gas uptake is above a set threshold
# This is a draft table to store gas uptake comparison data to be able to verify and easily update the classification process, should it be implemented
# class GasUptakeComparison(SQLModel, table=True):
#     gas_uptake_comparison_id: Optional[int] = Field(primary_key=True)
#     solvent_gas_uptake_id: int = Field(foreign_key="gasuptake.gas_uptake_id")
#     pl_gas_uptake_id: int = Field(foreign_key="gasuptake.gas_uptake_id")
#     gas_uptake_comparison_value: Optional[float] = None
#     gas_uptake_comparison_unit: Optional[str] = None

class Solubility(SQLModel, table=True):
    solubility_id: Optional[int] = Field(primary_key=True)
    porous_component_id: int = Field(foreign_key="porouscomponent.porous_component_id")
    solvent_id: int = Field(foreign_key="solvent.solvent_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    experimental: Optional[bool] = None
    solubility_value: Optional[float] = None
    solubility_unit: Optional[str] = None
    temperature_value: Optional[float] = None
    temperature_unit: Optional[str] = None
    std_dev: Optional[float] = None
    comment: Optional[str] = None

class StabilityType(SQLModel, table=True):
    stability_type_id: Optional[int] = Field(primary_key=True)
    stability_type: str  # Examples: "chemical", "dispersion", "aggregation" - add "gelation". nb. NOT "Thermal Stability"

class Stability(SQLModel, table=True):
    stability_id: Optional[int] = Field(primary_key=True)
    pl_id: int = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    experimental: Optional[bool] = None
    stability_type_id: int = Field(foreign_key="stabilitytype.stability_type_id")
    comment: Optional[str] = None  # from 'method' in JSON schema, e.g. determined by centrifugation
    stable_time_value: Optional[float] = None  # Time for which the candidate porous liquid was stable
    stable_time_unit: Optional[str] = None
    environment: Optional[str] = None  # environment in which stability was measured e.g. sealed vessel under air at room termperature and pressure
    breakdown_process: Optional[str] = None  # e.g. creaming, sedimentation, floculation, coalescence, Ostwald ripening
    zeta_potential_value: Optional[float] = None
    zeta_potential_unit: Optional[str] = None
    concentration_value: Optional[float] = None
    concentration_unit: Optional[str] = None
    

class ThermalProperty(SQLModel, table=True):
    thermal_property_id: Optional[int] = Field(primary_key=True)
    pl_id: int = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    experimental: Optional[bool] = None
    thermal_property_type_id: int = Field(foreign_key="thermalpropertytype.thermal_property_type_id")
    temperature_value: Optional[float] = None # matches JSON v23
    temperature_unit: Optional[str] = None
    comment: Optional[str] = None
    pressure_value: Optional[float] = None
    pressure_unit: Optional[str] = None
    concentration_value: Optional[float] = None
    concentration_unit: Optional[str] = None

class ThermalPropertyType(SQLModel, table=True):
    thermal_property_type_id: Optional[int] = Field(primary_key=True)
    name: str  # Examples: "melting_point", "decomposition", "glass_transition", "boiling_point"

class Viscosity(SQLModel, table=True):
    viscosity_id: Optional[int] = Field(primary_key=True)
    pl_id: int = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    viscosity_value: Optional[float] = None
    viscosity_unit: Optional[str] = None
    experimental: Optional[bool] = None
    temperature_value: Optional[float] = None
    temperature_unit: Optional[str] = None
    pressure_value: Optional[float] = None
    pressure_unit: Optional[str] = None
    comment: Optional[str] = None # matched to 'method' in JSON
    std_dev: Optional[float] = None
    concentration_value: Optional[float] = None
    concentration_unit: Optional[str] = None

class Density(SQLModel, table=True):
    Density_id: Optional[int] = Field(primary_key=True)
    pl_id: int = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    density_value: Optional[float] = None
    density_unit: Optional[str] = None
    experimental: Optional[bool] = None
    pressure_value: Optional[float] = None
    pressure_unit: Optional[str] = None
    temperature_value: Optional[float] = None
    temperature_unit: Optional[str] = None
    concentration_value: Optional[float] = None
    concentration_unit: Optional[str] = None

class GasRetention(SQLModel, table=True):
    gas_retention_id: Optional[int] = Field(primary_key=True)
    pl_id: int = Field(foreign_key="candidateporousliquid.pl_id")
    reference_id: int = Field(foreign_key="reference.reference_id")
    gas_id: int = Field(foreign_key="gas.gas_id")
    analytical_method_id: Optional[int] = Field(foreign_key="analyticalmethod.analytical_method_id")
    experimental: Optional[bool] = None
    concentration_value: Optional[float] = None
    concentration_unit: Optional[str] = None
    gas_retention_time_value: Optional[float] = None  # Time for which gas was retained
    gas_retention_time_unit: Optional[str] = None
    temperature_value: Optional[float] = None
    temperature_unit: Optional[str] = None
    pressure_value: Optional[float] = None
    pressure_unit: Optional[str] = None
    comment: Optional[str] = None # matched to 'method' in JSON

class AnalyticalMethod(SQLModel, table=True):
    analytical_method_id: Optional[int] = Field(primary_key=True)
    analytical_method_name: str

# specifying the database name/location
sqlite_file_name = "PLdb.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

# echo=True will make the engine print all the SQL statements it executes, which can help you understand what's happening.
# but remove it in production
engine = create_engine(sqlite_url, echo=True)

# making the database creation step into a function 
# so that we don't remake the database everytime we run a .py that imports a module from this .py file
def create_db_and_tables():
    SQLModel.metadata.create_all(engine) # creates the database.db file and creates the above tables in that database

# if we run this script from terminal, still create the database
if __name__ == "__main__":
    create_db_and_tables()

# note that generally we will not be using the function create_db_and_tables()
# as it is replaced by using the following
# first, make and save change in models python file linked in migrations>env.py e.g. porous_liquid.py
# then in terminal:
# alembic revision --autogenerate -m "Some  comment"
# alembic upgrade head