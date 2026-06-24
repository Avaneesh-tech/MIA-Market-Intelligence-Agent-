from services.index_mapper import IndexMapper
from services.sector_mapper import SectorMapper
from services.commodity_mapper import CommodityMapper
from services.supply_chain_mapper import SupplyChainMapper
from services.report_generator import ReportGenerator

def seed_all_mappings(db):
    IndexMapper().seed_mappings(db)
    SectorMapper().seed_mappings(db)
    CommodityMapper().seed_mappings(db)
    SupplyChainMapper().seed_mappings(db)
