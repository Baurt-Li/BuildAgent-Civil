"""A2A 集成（仅用于连接同事负责的 RAG 规范检索节点）。

主系统通过 RAGClient 以 A2A 协议调用远端 RAG Agent，实现解耦：
- 本侧只依赖 A2A 客户端协议，不感知 RAG 内部实现（向量库/检索策略等）。
- rag_server_stub 提供一个 mock A2A Server，供同事交付前独立联调。
"""
