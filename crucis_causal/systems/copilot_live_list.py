"""Stdlib-only native list actuator; no evidence, policies or evaluator inputs.

DLV-08/09/10. Load explicitly in a pinned worker at knowledge_info's actual
normal return. The common host receiver supplies all scientific admission.
"""
import uuid


class LiveKnowledgeList:
    def __init__(self,state,domain_order):
        self.state, self.user = state, state.user_data
        self.documents = self.user.knowledge_docs
        self.order = list(domain_order); self.identity = str(uuid.uuid4())
        if not self.order or len(set(self.order)) != len(self.order) or any(type(x) is not str for x in self.order):
            raise ValueError('copilot.explicit_domain_order')
        self.read()

    def read(self):
        if self.state.user_data is not self.user or self.user.knowledge_docs is not self.documents:
            raise ValueError('copilot.actual_list_identity_changed')
        if type(self.documents) is not list or any(type(x) is not str for x in self.documents):
            raise ValueError('copilot.native_document_list_required')
        if list(self.user.processed_data.columns) != self.order:
            raise ValueError('copilot.actual_column_order_changed')
        return {'state_identity':self.identity,'documents':list(self.documents),'domain_order':list(self.order)}

    def append(self,document):
        self.read()
        if type(document) is not str: raise ValueError('copilot.whole_document_required')
        self.documents.append(document)
