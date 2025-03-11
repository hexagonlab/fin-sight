from typing import Dict, Type
from .interfaces import StatementConverter
from .bank_converters.khan_converter import KhanBankConverter
from .bank_converters.khan_kiosk_converter import KhanKioskConverter
from .bank_converters.state_bank_converter import StateBankConverter
from .bank_converters.tdb_converter import TDBConverter
from .bank_converters.arig_converter import ArigBankConverter
from .bank_converters.golomt_converter import GolomtBankConverter
from .bank_converters.capitron_converter import CapitronBankConverter
from .bank_converters.mbank_converter import MBankConverter
from .bank_converters.xac_ib_converter import XacIBConverter
from .bank_converters.xac_ib_org_converter import XacIBOrgConverter
# Import other converters...


class StatementConverterFactory:
    """Factory for creating appropriate statement converters"""

    _converters: Dict[str, Type[StatementConverter]] = {
        "khan": KhanBankConverter,
        "khan_kiosk": KhanKioskConverter,
        "khan_kiosk2": KhanKioskConverter,
        "state": StateBankConverter,
        "tdb": TDBConverter,
        "arig": ArigBankConverter,
        "golomt": GolomtBankConverter,
        "capitron": CapitronBankConverter,
        "capitron2": CapitronBankConverter,
        "mbank": MBankConverter,
        "xac_ib": XacIBConverter,
        "xac_ib_org": XacIBOrgConverter,
        # Add other converters...
    }

    @classmethod
    def get_converter(cls, bank_type: str) -> StatementConverter:
        """Get appropriate converter for bank type"""
        converter_class = cls._converters.get(bank_type)
        if not converter_class:
            raise ValueError(f"No converter found for bank type: {bank_type}")
        return converter_class()
