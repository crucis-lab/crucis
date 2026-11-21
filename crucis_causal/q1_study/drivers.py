"""Explicit product bindings to already-installed S3 Native drivers."""
from dataclasses import dataclass
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError,canonical
from crucis_causal.execution.registry import _verify_implementation
from .records import PRODUCTS


@dataclass(frozen=True)
class Product:
    name: str
    descriptor: api.ExactDriverDescriptor
    query: bytes
    source: bytes
    purpose: str
    def __post_init__(self):
        if self.name not in PRODUCTS or self.purpose not in ('controlled_fixture','main_study') or not self.query or not self.source:
            raise ExecutionError('study.product_binding')
        if not isinstance(self.descriptor,api.ExactDriverDescriptor):raise ExecutionError('study.actual_driver_descriptor_required')
        _verify_implementation(self.descriptor.implementation)


class Products:
    def __init__(self,products=()):
        self._entries={}
        for product in products:
            if not isinstance(product,Product) or product.name in self._entries:raise ExecutionError('study.duplicate_product')
            self._entries[product.name]=product
    def require(self,name,registry,*,purpose,query,source):
        product=self._entries.get(name)
        if product is None:raise ExecutionError('study.product_uninstalled')
        actual=registry.lookup(product.descriptor.operation)
        if (actual.method is not product.descriptor.method or actual.implementation!=product.descriptor.implementation or
            canonical(actual.component)!=canonical(product.descriptor.component) or product.purpose!=purpose or
            product.query!=query or product.source!=source):raise ExecutionError('study.product_identity_or_purpose_mismatch')
        return product
