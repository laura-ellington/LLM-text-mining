from sqlmodel import Session, select
from pathlib import Path
import json
import logging
from typing import Dict, Any, Optional
import re

from SQL.pl_models import (
    engine, PorousComponent, CandidatePorousLiquid, 
    Solvent, Reference, Author, AuthorReference, 
    Solubility, GasUptake, Gas, PoreSize, ParticleSize, 
    Density, Viscosity, StabilityType, Stability, 
    ThermalProperty, ThermalPropertyType, GasRetention,
    AnalyticalMethod, WindowDiameter,
    CandidatePorousLiquidReference, PorousComponentReference,
    PorousComponentType, PorousLiquidType, PorousLiquidClass
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create a separate logger for errors
error_logger = logging.getLogger('error_logger')
error_handler = logging.FileHandler('json_to_db_errors.txt', mode='a', encoding='utf-8')
error_handler.setLevel(logging.ERROR)
error_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
error_handler.setFormatter(error_formatter)
error_logger.addHandler(error_handler)
error_logger.setLevel(logging.ERROR)

def safe_get_nested(data, *keys):
    """Safely get nested dictionary values, returning None if any level is None"""
    current = data
    for key in keys:
        if current is None or not isinstance(current, dict):
            return None
        current = current.get(key)
    return current

def get_or_create_reference(session: Session, ref_data: Dict[Any, Any]) -> Reference:
    """Get existing reference or create new one"""
    doi = ref_data.get('doi')
    if not doi:
        # If no DOI, we can't reliably identify duplicates, so create a new entry
        reference = Reference(
            DOI=None,
            title=ref_data.get('title'),
            journal=ref_data.get('journal', {}).get('name') if ref_data.get('journal') else None,
            year=ref_data.get('year'),
            volume=ref_data.get('journal', {}).get('volume') if ref_data.get('journal') else None,
            pages=ref_data.get('journal', {}).get('pages') if ref_data.get('journal') else None
        )
        session.add(reference)
        session.commit()
        session.refresh(reference)
        return reference
    
    # If DOI exists, check for existing reference
    stmt = select(Reference).where(Reference.DOI == doi)
    result = session.exec(stmt).first()
    
    if not result:
        reference = Reference(
            DOI=doi,
            title=ref_data.get('title'),
            journal=ref_data.get('journal', {}).get('name') if ref_data.get('journal') else None,
            year=ref_data.get('year'),
            volume=ref_data.get('journal', {}).get('volume') if ref_data.get('journal') else None,
            pages=ref_data.get('journal', {}).get('pages') if ref_data.get('journal') else None
        )
        session.add(reference)
        session.commit()
        session.refresh(reference)
        return reference
    return result

def get_or_create_authors(session: Session, authors_data: list, reference_id: int):
    """Create authors and author-reference relationships"""
    if not authors_data:
        # If no authors data, skip this step
        return
        
    for position, author_data in enumerate(authors_data, 1):
        if not author_data or not isinstance(author_data, dict):
            # Skip invalid author data
            continue
            
        author_id = author_data.get('authorId')
        author_name = author_data.get('name')
        
        # Skip if both authorId and name are missing
        if not author_id and not author_name:
            continue
            
        # Try to find existing author by authorId if it exists
        author = None
        if author_id:
            stmt = select(Author).where(Author.semantic_scholar_id == author_id)
            author = session.exec(stmt).first()
        
        if not author:
            author = Author(
                author_name=author_name,
                semantic_scholar_id=author_id
            )
            session.add(author)
            session.commit()
            session.refresh(author)
        
        # Create author-reference relationship
        author_ref = AuthorReference(
            author_id=author.author_id,
            reference_id=reference_id,
            author_position=position
        )
        session.add(author_ref)

def get_or_create_solvent(session: Session, solvent_name: str) -> Solvent:
    """Get existing solvent or create new one"""
    stmt = select(Solvent).where(Solvent.name == solvent_name)
    result = session.exec(stmt).first()
    
    if not result:
        solvent = Solvent(name=solvent_name)
        session.add(solvent)
        session.commit()
        session.refresh(solvent)
        return solvent
    return result

def get_or_create_stability_type(session: Session, type_name: str) -> StabilityType:
    # Add validation for None/empty type names
    if not type_name or type_name.strip() == "":
        type_name = "unknown"
    
    stmt = select(StabilityType).where(StabilityType.stability_type == type_name)
    result = session.exec(stmt).first()
    if not result:
        stability_type = StabilityType(stability_type=type_name)
        session.add(stability_type)
        session.commit()
        session.refresh(stability_type)
        return stability_type
    return result

def get_or_create_thermal_property_type(session: Session, type_name: str) -> ThermalPropertyType:
    # Add validation for None/empty type names
    if not type_name or type_name.strip() == "":
        type_name = "unknown"  # or skip this thermal property entirely
    
    stmt = select(ThermalPropertyType).where(ThermalPropertyType.name == type_name)
    result = session.exec(stmt).first()
    if not result:
        thermal_type = ThermalPropertyType(name=type_name)
        session.add(thermal_type)
        session.commit()
        session.refresh(thermal_type)
        return thermal_type
    return result

# def parse_temperature(temp_str: str) -> tuple[float, str]:
#     """
#     Parse temperature string and return (value, unit)
#     Examples:
#     '303 K' -> (303.0, 'K')
#     '25°C' -> (25.0, '°C')
#     """
#     if not temp_str or not isinstance(temp_str, str):
#         return None, None
        
#     # Remove spaces between number and unit
#     temp_str = temp_str.replace(' ', '')
    
#     # Match number followed by unit
#     match = re.match(r'(-?\d+\.?\d*)(K|°C|C)', temp_str)
#     if not match:
#         return None, None
        
#     value, unit = match.groups()
#     value = float(value)
    
#     # Standardize unit format
#     if unit in ['C', '°C']:
#         unit = '°C'
        
#     return value, unit

def create_component_types(session: Session):
    """Create standard porous component types if they don't exist"""
    types = [
        "POC", "MOC", "MOF", "COF", "zeolite", 
        "cyclodextrin", "cage", "other"
    ]
    
    type_map = {}
    for type_name in types:
        stmt = select(PorousComponentType).where(
            PorousComponentType.porous_component_type_name == type_name
        )
        result = session.exec(stmt).first()
        
        if not result:
            pc_type = PorousComponentType(porous_component_type_name=type_name)
            session.add(pc_type)
            session.commit()
            session.refresh(pc_type)
            type_map[type_name] = pc_type
        else:
            type_map[type_name] = result
    
    return type_map

def create_pl_types(session: Session):
    """Create standard porous liquid types if they don't exist"""
    # Each type must have a specific ID as defined in the schema
    types = {
        1: "Type I",
        2: "Type II",
        3: "Type III",
        4: "Type IV"
    }
    
    for type_id, type_name in types.items():
        stmt = select(PorousLiquidType).where(
            PorousLiquidType.porous_liquid_type_id == type_id
        )
        result = session.exec(stmt).first()
        
        if not result:
            pl_type = PorousLiquidType(
                porous_liquid_type_id=type_id,
                porous_liquid_type_name=type_name
            )
            session.add(pl_type)
    
    session.commit()

def create_analytical_methods(session: Session):
    """Create standard analytical methods if they don't exist"""
    methods = [
        "DLS", "optical microscopy", "SEM", "HPLC", 
        "1H NMR", "13C NMR", "TGA", "DSC", "XRD", 
        "GC", "GC-MS", "LC-MS", "UV-Vis", "FTIR", 
        "Raman", "XPS", "XRF"
    ]
    
    for method_name in methods:
        stmt = select(AnalyticalMethod).where(
            AnalyticalMethod.analytical_method_name == method_name
        )
        result = session.exec(stmt).first()
        
        if not result:
            method = AnalyticalMethod(analytical_method_name=method_name)
            session.add(method)
    
    session.commit()

def create_pl_classes(session: Session):
    """Create standard porous liquid classes if they don't exist"""
    classes = ["neat", "solution", "dispersion"]
    
    for class_name in classes:
        stmt = select(PorousLiquidClass).where(
            PorousLiquidClass.porous_liquid_class_name == class_name
        )
        result = session.exec(stmt).first()
        
        if not result:
            pl_class = PorousLiquidClass(porous_liquid_class_name=class_name)
            session.add(pl_class)
    
    session.commit()

def map_component_type(raw_type: str) -> str:
    """Map raw component type strings to standardized values"""
    if not raw_type:
        return "other"
    
    raw_type = raw_type.lower().replace(" ", "").replace("-", "")
    
    # Define mapping from JSON format to database format
    type_mapping = {
        "porousorganiccage(poc)": "POC",
        "metalorganiccage(moc)": "MOC", 
        "metalorganicframework(mof)": "MOF",
        "covalentorganicframework(cof)": "COF",
        "zeolite": "zeolite",
        "cyclodextrin": "cyclodextrin",
        "cage": "cage",
        "mof": "MOF",
        "other": "other"
    }
    
    return type_mapping.get(raw_type, "other")

def get_pl_class_id(session: Session, pl_type: int) -> int:
    """Map porous liquid type to class and return class_id"""
    if pl_type in [1, 4]:
        class_name = "neat"
    elif pl_type == 2:
        class_name = "solution"
    elif pl_type == 3:
        class_name = "dispersion"
    else:
        return None

    stmt = select(PorousLiquidClass).where(
        PorousLiquidClass.porous_liquid_class_name == class_name
    )
    result = session.exec(stmt).first()
    return result.porous_liquid_class_id if result else None

def get_or_create_pc(session: Session, pc_data: dict, type_id: int) -> PorousComponent:
    """Get existing porous component or create new one based on name"""
    # Try to find existing PC with same name
    stmt = select(PorousComponent).where(
        PorousComponent.porous_component_name == pc_data['name']
    )
    result = session.exec(stmt).first()
    
    if not result:
        pc = PorousComponent(
            porous_component_name=pc_data['name'],
            topology=pc_data['topology'],
            porous_component_type=type_id
        )
        session.add(pc)
        session.commit()
        session.refresh(pc)
        return pc
    return result

def process_json_file(file_path: Path):
    """Process a single JSON file and upload its data to the database"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        with Session(engine) as session:
            # Create reference first
            reference = get_or_create_reference(session, data['reference'])
            get_or_create_authors(session, data['reference']['authors'], reference.reference_id)
            component_types = create_component_types(session)
            
            # Process porous components
            for pc_data in data['content'].get('porous_component', []):
                # Map component type to standardized value and get type_id
                std_type = map_component_type(pc_data['type'])
                type_id = component_types[std_type].porous_component_type_id

                # Get or create porous component
                pc = get_or_create_pc(session, pc_data, type_id)

                # Create reference relationship if doesn't exist
                stmt = select(PorousComponentReference).where(
                    PorousComponentReference.porous_component_id == pc.porous_component_id,
                    PorousComponentReference.reference_id == reference.reference_id
                )
                if not session.exec(stmt).first():
                    pc_ref = PorousComponentReference(
                        porous_component_id=pc.porous_component_id,
                        reference_id=reference.reference_id
                    )
                    session.add(pc_ref)

                # Add pore size data
                for pore in pc_data.get('pore_diameter', []):
                    pore_size = PoreSize(
                        porous_component_id=pc.porous_component_id,
                        reference_id=reference.reference_id,
                        pore_diameter_value=pore.get('value'),
                        pore_diameter_unit=pore.get('unit')
                    )
                    session.add(pore_size)

                # Add window diameter data
                for window in pc_data.get('window_diameter', []):
                    window_diameter = WindowDiameter(
                        porous_component_id=pc.porous_component_id,
                        reference_id=reference.reference_id,
                        window_diameter_value=window.get('value'),
                        window_diameter_unit=window.get('unit')
                    )
                    session.add(window_diameter)

                # Add particle size data - now using analytical method
                if pc_data.get('particle_size'):
                    particle = pc_data['particle_size']
                    method_name = particle.get('method') or 'unknown'
                    analytical_method = get_or_create_analytical_method(session, method_name)
                    particle_size = ParticleSize(
                        porous_component_id=pc.porous_component_id,
                        reference_id=reference.reference_id,
                        particle_diameter_value=particle.get('value'),
                        particle_diameter_unit=particle.get('unit'),
                        analytical_method_id=analytical_method.analytical_method_id
                    )
                    session.add(particle_size)

                # Add solubility data if present
                for sol_data in pc_data.get('solubility', []):
                    if sol_data.get('solvent'):
                        solvent = get_or_create_solvent(session, sol_data['solvent'])
                        solubility = Solubility(
                            porous_component_id=pc.porous_component_id,
                            solvent_id=solvent.solvent_id,
                            reference_id=reference.reference_id,
                            solubility_value=sol_data.get('value'),
                            solubility_unit=sol_data.get('unit'),
                            temperature_value=sol_data.get('temperature', {}).get('value'),
                            temperature_unit=sol_data.get('temperature', {}).get('unit'),
                            # experimental=sol_data.get('experimental')
                        )
                        session.add(solubility)
                
                # Process porous liquids associated with this component
                for pl_data in data['content'].get('porous_liquid', []):
                    if pl_data['porous_component_id'] == pc_data['porous_component_id']:
                        # Get solvent first
                        solvent = None
                        if pl_data.get('solvent'):
                            solvent = get_or_create_solvent(session, pl_data['solvent'])

                        # Get or create porous liquid
                        pl = get_or_create_pl(
                            session=session,
                            pc_id=pc.porous_component_id,
                            pl_type=pl_data['pl_type'],
                            solvent_id=solvent.solvent_id if solvent else None,
                            pc_name=pc_data['name']
                        )

                        # Create porous liquid reference relationship if doesn't exist
                        stmt = select(CandidatePorousLiquidReference).where(
                            CandidatePorousLiquidReference.pl_id == pl.pl_id,
                            CandidatePorousLiquidReference.reference_id == reference.reference_id
                        )
                        if not session.exec(stmt).first():
                            pl_ref = CandidatePorousLiquidReference(
                                pl_id=pl.pl_id,
                                reference_id=reference.reference_id
                            )
                            session.add(pl_ref)
                            session.commit()
                            session.refresh(pl_ref)

                        # Add density data with split pressure and temperature
                        if pl_data.get('density'):
                            d = pl_data['density']
                            density = Density(
                                pl_id=pl.pl_id,
                                reference_id=reference.reference_id,
                                density_value=d.get('value'),
                                density_unit=d.get('unit'),
                                temperature_value=d.get('temperature', {}).get('value'),
                                temperature_unit=d.get('temperature', {}).get('unit'),
                                pressure_value=d.get('pressure', {}).get('value'),
                                pressure_unit=d.get('pressure', {}).get('unit'),
                                concentration_value=d.get('pl_concentration', {}).get('value'),
                                concentration_unit=d.get('pl_concentration', {}).get('unit'),
                                # experimental=d.get('experimental')
                            )
                            session.add(density)

                        # Add thermal properties
                        for tp_data in pl_data.get('thermal_properties', []):
                            try:
                                prop_type = get_or_create_thermal_property_type(session, tp_data['property_type'])
                                thermal_prop = ThermalProperty(
                                    pl_id=pl.pl_id,
                                    reference_id=reference.reference_id,
                                    thermal_property_type_id=prop_type.thermal_property_type_id,
                                    temperature_value=tp_data.get('value'),
                                    temperature_unit=tp_data.get('unit'),
                                    pressure_value=safe_get_nested(tp_data, 'pressure', 'value'),
                                    pressure_unit=safe_get_nested(tp_data, 'pressure', 'unit'),
                                    concentration_value=safe_get_nested(tp_data, 'pl_concentration', 'value'),
                                    concentration_unit=safe_get_nested(tp_data, 'pl_concentration', 'unit')
                                )
                                session.add(thermal_prop)
                            except Exception as e:
                                error_logger.error(f"Error processing thermal property for pl_id {pl.pl_id}: {str(e)} - Data: {tp_data}")
                                continue

                        # Add stability data
                        for stab_data in pl_data.get('stability', []):
                            try:
                                # Validate property_type before using it
                                property_type = stab_data.get('property_type')
                                if not property_type:
                                    error_logger.error(f"Skipping stability data with missing property_type: {stab_data}")
                                    continue
                                    
                                stab_type = get_or_create_stability_type(session, property_type)
                                
                                # Safe extraction of zeta potential value with type validation
                                zeta_value = safe_get_nested(stab_data, 'zeta_potential', 'value')
                                if zeta_value is not None:
                                    try:
                                        zeta_value = float(zeta_value)
                                    except (ValueError, TypeError):
                                        error_logger.error(f"Invalid zeta_potential value '{zeta_value}' - setting to None")
                                        zeta_value = None
                                
                                stability = Stability(
                                    pl_id=pl.pl_id,
                                    reference_id=reference.reference_id,
                                    stability_type_id=stab_type.stability_type_id,
                                    comment=stab_data.get('method'),
                                    stable_time_value=safe_get_nested(stab_data, 'stable_time', 'value'),
                                    stable_time_unit=safe_get_nested(stab_data, 'stable_time', 'unit'),
                                    zeta_potential_value=zeta_value,
                                    zeta_potential_unit=safe_get_nested(stab_data, 'zeta_potential', 'unit'),
                                    # experimental=stab_data.get('experimental'),
                                    concentration_value=safe_get_nested(stab_data, 'pl_concentration', 'value'),
                                    concentration_unit=safe_get_nested(stab_data, 'pl_concentration', 'unit')
                                )
                                session.add(stability)
                            except Exception as e:
                                error_logger.error(f"Error processing stability data for pl_id {pl.pl_id}: {str(e)} - Data: {stab_data}")
                                continue

                        # Add viscosity data
                        if pl_data.get('viscosity'):
                            try:
                                v = pl_data['viscosity']
                                viscosity = Viscosity(
                                    pl_id=pl.pl_id,
                                    reference_id=reference.reference_id,
                                    viscosity_value=v.get('value'),
                                    viscosity_unit=v.get('unit'),
                                    temperature_value=safe_get_nested(v, 'temperature', 'value'),
                                    temperature_unit=safe_get_nested(v, 'temperature', 'unit'),
                                    comment=v.get('method'),
                                    # experimental=v.get('experimental'),
                                    concentration_value=safe_get_nested(v, 'pl_concentration', 'value'),
                                    concentration_unit=safe_get_nested(v, 'pl_concentration', 'unit')
                                )
                                session.add(viscosity)
                            except Exception as e:
                                error_logger.error(f"Error processing viscosity data for pl_id {pl.pl_id}: {str(e)} - Data: {pl_data.get('viscosity')}")
                                continue

                        # Add gas retention data
                        for gr_data in pl_data.get('gas_retention_time', []):
                            try:
                                gas = get_or_create_gas(session, gr_data['gas'])
                                method_name = gr_data.get('method') or 'unknown'
                                analytical_method = get_or_create_analytical_method(session, method_name)
                                gas_retention = GasRetention(
                                    pl_id=pl.pl_id,
                                    reference_id=reference.reference_id,
                                    gas_id=gas.gas_id,
                                    analytical_method_id=analytical_method.analytical_method_id,
                                    # experimental=gr_data.get('experimental'),
                                    gas_retention_time_value=gr_data.get('value'),
                                    gas_retention_time_unit=gr_data.get('unit'),
                                    temperature_value=safe_get_nested(gr_data, 'temperature', 'value'),
                                    temperature_unit=safe_get_nested(gr_data, 'temperature', 'unit'),
                                    pressure_value=safe_get_nested(gr_data, 'pressure', 'value'),
                                    pressure_unit=safe_get_nested(gr_data, 'pressure', 'unit'),
                                    concentration_value=safe_get_nested(gr_data, 'pl_concentration', 'value'),
                                    concentration_unit=safe_get_nested(gr_data, 'pl_concentration', 'unit'),
                                    comment=gr_data.get('method')
                                )
                                session.add(gas_retention)
                            except Exception as e:
                                error_logger.error(f"Error processing gas retention data for pl_id {pl.pl_id}: {str(e)} - Data: {gr_data}")
                                continue

                        # Process gas uptake data
                        for gu_data in pl_data.get('gas_uptake_capacity', []):
                            try:
                                if gu_data.get('gas'):
                                    gas = get_or_create_gas(session, gu_data['gas'])
                                    
                                    gas_uptake = GasUptake(
                                        pl_id=pl.pl_id,
                                        gas_id=gas.gas_id,
                                        reference_id=reference.reference_id,
                                        gas_uptake_value=gu_data.get('value'),
                                        gas_uptake_unit=gu_data.get('unit'),
                                        temperature_value=safe_get_nested(gu_data, 'temperature', 'value'),
                                        temperature_unit=safe_get_nested(gu_data, 'temperature', 'unit'),
                                        pressure_value=safe_get_nested(gu_data, 'pressure', 'value'),
                                        pressure_unit=safe_get_nested(gu_data, 'pressure', 'unit'),
                                        concentration_value=safe_get_nested(gu_data, 'pl_concentration', 'value'),
                                        concentration_unit=safe_get_nested(gu_data, 'pl_concentration', 'unit')
                                    )
                                    session.add(gas_uptake)
                            except Exception as e:
                                error_logger.error(f"Error processing gas uptake data for pl_id {pl.pl_id}: {str(e)} - Data: {gu_data}")
                                continue
            
            session.commit()
            logger.info(f"Successfully processed {file_path}")
            
    except Exception as e:
        error_message = f"Error processing {file_path}: {str(e)}"
        logger.error(error_message)
        error_logger.error(f"File: {file_path}")
        error_logger.error(f"Error: {str(e)}")
        error_logger.error(f"Error type: {type(e).__name__}")
        import traceback
        error_logger.error(f"Traceback: {traceback.format_exc()}")
        error_logger.error("=" * 80)

def get_or_create_gas(session: Session, gas_name: str) -> Gas:
    """Get existing gas or create new one"""
    stmt = select(Gas).where(Gas.gas_name == gas_name)
    result = session.exec(stmt).first()
    
    if not result:
        gas = Gas(gas_name=gas_name)
        session.add(gas)
        session.commit()
        session.refresh(gas)
        return gas
    return result

def get_or_create_analytical_method(session: Session, method_name: str) -> AnalyticalMethod:
    """Get existing analytical method or create new one"""
    # Add validation for None/empty method names
    if not method_name or method_name.strip() == "":
        method_name = "unknown"
    
    stmt = select(AnalyticalMethod).where(AnalyticalMethod.analytical_method_name == method_name)
    result = session.exec(stmt).first()
    if not result:
        method = AnalyticalMethod(analytical_method_name=method_name)
        session.add(method)
        session.commit()
        session.refresh(method)
        return method
    return result

def get_or_create_pl(session: Session, pc_id: int, pl_type: int, solvent_id: Optional[int], pc_name: str) -> CandidatePorousLiquid:
    """Get existing porous liquid or create new one based on component name"""
    # Try to find existing PL with same component and solvent
    stmt = select(CandidatePorousLiquid).join(
        PorousComponent
    ).where(
        PorousComponent.porous_component_name == pc_name,
        CandidatePorousLiquid.solvent_id == solvent_id
    )
    result = session.exec(stmt).first()
    
    if not result:
        pl = CandidatePorousLiquid(
            porous_liquid_type_id=pl_type,
            porous_component_id=pc_id,
            solvent_id=solvent_id,
            porous_liquid_class_id=get_pl_class_id(session, pl_type),
            porous=True
        )
        session.add(pl)
        session.commit()
        session.refresh(pl)
        return pl
    return result

def main():
    """Process all JSON files in the responses directory"""
    responses_dir = Path("GPT/batches/responses/4o_all_papers_run_2")
    try:
        # Create lookup tables first
        with Session(engine) as session:
            create_component_types(session)
            create_pl_types(session)
            create_pl_classes(session)
            create_analytical_methods(session)
        
        # Process files
        for json_file in responses_dir.glob("response_*.json"):
            logger.info(f"Processing {json_file}")
            process_json_file(json_file)
            
    except Exception as e:
        logger.error(f"Error in main: {str(e)}")

if __name__ == "__main__":
    main()
