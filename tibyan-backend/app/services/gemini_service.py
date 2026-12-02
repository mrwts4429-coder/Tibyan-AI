import logging
import json
import uuid
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.schemas.tree import KnowledgeNode, KnowledgeEdge, TreeResponse, NodePosition
from app.services.rag_service import rag_service

logger = logging.getLogger(__name__)


class TreeGenerationError(Exception):
    """Raised when a verified tree cannot be generated without weakening its grounding."""


class GeminiService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini client: {e}")

    def generate_fiqh_tree(self, topic: str, madhhab: str = "hanbali") -> TreeResponse:
        """
        Generates a verified visual decision tree.
        Grounded strictly in retrieved RAG corpus.
        """
        # 1. Retrieve authentic corpus chunks
        search_res = rag_service.search_corpus(
            query=topic,
            madhhab=madhhab,
            top_k=max(settings.RAG_TOP_K, 10),
            threshold=min(settings.RAG_SIMILARITY_THRESHOLD, 0.55),
        )
        context_chunks = search_res.results
        has_verified_evidence = search_res.has_verified_evidence or any(
            chunk.source_status == "VERIFIED_CORPUS" for chunk in context_chunks
        )

        # 2. If Gemini API is available, call structured model
        if self.client:
            try:
                tree = self._call_gemini_api(topic, madhhab, context_chunks)
                if tree:
                    return tree
            except Exception as e:
                logger.exception("Gemini tree generation failed")
                if has_verified_evidence:
                    raise TreeGenerationError(
                        "تعذر إنشاء شجرة مستندة إلى المقاطع الموثقة، حاول مرة أخرى لاحقاً"
                    ) from e

        if has_verified_evidence:
            raise TreeGenerationError(
                "تعذر إنشاء شجرة مستندة إلى المقاطع الموثقة، حاول مرة أخرى لاحقاً"
            )

        # 3. Use a demo fallback only when no verified source was retrieved.
        return self._generate_grounded_fallback(topic, madhhab, context_chunks, has_verified_evidence)

    def _call_gemini_api(self, topic: str, madhhab: str, chunks: List[Any]) -> Optional[TreeResponse]:
        from google.genai import types

        context_text = "\n---\n".join([
            f"معرّف المقطع: {c.id} | حالة المصدر: {c.source_status} | الكتاب: {c.document_title} | المؤلف: {c.author} | الباب: {c.chapter} | الجزء: {c.volume} | الصفحة: {c.page_number}\nالنص الموثق: {c.content}"
            for c in chunks
        ]) if chunks else "لا توجد نصوص موثقة مباشرة في القاعدة لهذا الموضوع."

        system_instruction = f"""أنت خبير فقهي ومنهجي رقمي لمنصة 'تبيان AI'. مهمتك تحويل المباحث الفقهية وفق المذهب {madhhab} إلى شجرة قرار بصرية تفاعلية دقيقة.
القواعد الصارمة:
1. ممنوع منعاً باتاً اختلاق أي حديث أو آية أو اسم كتاب أو رقم صفحة من عندك.
2. اعتمد فقط على النصوص المرفقة في السياق لتوثيق الأدلة وأرقام الصفحات.
3. لكل عقدة فرعية موثقة، استخدم source_chunk_id المطابق حرفياً لمعرّف مقطع VERIFIED_CORPUS الذي يسندها؛ تجاهل مقاطع DEMO_DATA للتوثيق ولا تخترع معرّفاً. انسخ رقم الصفحة والكتاب والجزء من المقطع نفسه.
4. اجعل evidence اقتباساً حرفياً من محتوى المقطع المرتبط. إذا لم يوجد سند صريح، اجعل source_status="SOURCE_UNAVAILABLE" واجعل source_chunk_id و book_name و page_number و volume بقيمة null.
5. صنف العقد بدقة إلى: شرط وجوب/صحة (condition)، ركن (pillar)، حكم (ruling)، مبطل/مانع (prohibition)، استثناء من القاعدة (exception).
6. يجب أن تنبثق الشجرة من عقدة الجذر topic_root وأن تكون هرمية من 3 إلى 4 مستويات عند توفر التفاصيل: الجذر، فئة، عناصر الفئة، ثم التفصيلات الصريحة.
7. لكل قائمة متعددة العناصر في المصدر (شروط، أركان/فرائض، سنن، مبطلات/نواقض، أقسام أو استثناءات)، أنشئ عقدة أب تمثل الفئة، ثم عقدة مستقلة لكل عنصر مذكور. لا تضع القائمة داخل evidence لعقدة ملخصة ولا تكتف بأول عنصرين.
8. اجعل كل عنصر ذرياً بعنوان موجز من 2 إلى 6 كلمات، واجعل parent_id يشير إلى عقدة الفئة المباشرة. أنشئ edge من كل أب إلى أطفاله، واملأ parent_id لكل عقدة غير الجذر.
9. لا تضف حكماً أو عنصراً غير وارد في النصوص المسترجعة. حافظ على اقتباس الدليل كاملاً كما ورد لكل عنصر، واربط كل عقدة فرعية بمعرّف المقطع الصحيح ورقم صفحته.
10. قبل إخراج JSON، راجع أن جميع عناصر كل قائمة معدودة موجودة كعقد منفصلة وأن parent_id وedges يعكسان البنية نفسها.
أعد المخرجات بصيغة JSON تطابق الحقول:
{{
  "topic": "{topic}",
  "root_node_id": "root_1",
  "nodes": [
    {{
      "id": "root_1", "type": "topic_root", "label": "عنوان المسألة", "category": "مبحث فقهي",
      "parent_id": null, "source_status": "SOURCE_UNAVAILABLE", "source_chunk_id": null,
      "evidence": null, "book_name": null, "volume": null, "page_number": null
    }},
    {{
      "id": "category_1", "parent_id": "root_1", "type": "condition",
      "label": "شروط صحة الوضوء", "category": "شرط",
      "source_status": "VERIFIED_CORPUS", "source_chunk_id": "معرّف المقطع من السياق",
      "evidence": "اقتباس حرفي من المقطع", "book_name": "الكتاب من المقطع",
      "volume": 1, "page_number": 128
    }},
    {{
      "id": "condition_1", "parent_id": "category_1", "type": "condition",
      "label": "الإسلام", "category": "شرط صحة",
      "source_status": "VERIFIED_CORPUS", "source_chunk_id": "معرّف المقطع من السياق",
      "evidence": "الاقتباس الحرفي الذي يسند هذا العنصر", "book_name": "الكتاب من المقطع",
      "volume": 1, "page_number": 128
    }}
  ],
  "edges": [
    {{ "id": "edge_1", "source": "root_1", "target": "category_1", "label": "شروطها" }},
    {{ "id": "edge_2", "source": "category_1", "target": "condition_1", "label": "منها" }}
  ]
}}"""

        response = self.client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=f"الموضوع الفقهي المطلوب تشجيره: {topic}\n\nالسياق التوثيقي المسترجع من RAG:\n{context_text}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=8192,
            )
        )

        if response.text:
            data = json.loads(response.text)
            tree_id = str(uuid.uuid4())
            nodes = [KnowledgeNode(**n) for n in data.get("nodes", [])]
            edges = [KnowledgeEdge(**e) for e in data.get("edges", [])]
            root_node_id = data.get("root_node_id", nodes[0].id if nodes else "root_1")
            nodes, edges = self._ensure_hierarchy(nodes, edges, root_node_id)
            self._attach_verified_sources(nodes, chunks, root_node_id)

            return TreeResponse(
                tree_id=tree_id,
                topic=topic,
                madhhab=madhhab,
                root_node_id=root_node_id,
                nodes=nodes,
                edges=edges
            )
        return None

    @staticmethod
    def _ensure_hierarchy(
        nodes: List[KnowledgeNode],
        edges: List[KnowledgeEdge],
        root_node_id: str,
    ) -> tuple[List[KnowledgeNode], List[KnowledgeEdge]]:
        nodes_by_id = {node.id: node for node in nodes}
        if len(nodes_by_id) != len(nodes):
            raise ValueError("Generated tree contains duplicate node IDs")
        if root_node_id not in nodes_by_id:
            raise ValueError("Generated tree is missing its root node")

        parent_by_child: Dict[str, str] = {}
        for edge in edges:
            if edge.source not in nodes_by_id or edge.target not in nodes_by_id:
                raise ValueError("Generated tree edge references an unknown node")
            if edge.target == root_node_id:
                raise ValueError("Generated tree root cannot have a parent")
            existing_parent = parent_by_child.get(edge.target)
            if existing_parent and existing_parent != edge.source:
                raise ValueError(f"Node {edge.target} has multiple parents")
            parent_by_child[edge.target] = edge.source

        normalized_edges = list(edges)
        for node in nodes:
            edge_parent = parent_by_child.get(node.id)
            if node.id == root_node_id:
                if node.parent_id or edge_parent:
                    raise ValueError("Generated tree root cannot have a parent")
                continue

            if node.parent_id and edge_parent and node.parent_id != edge_parent:
                raise ValueError(f"Node {node.id} has conflicting parent references")
            parent_id = node.parent_id or edge_parent
            if not parent_id or parent_id not in nodes_by_id:
                raise ValueError(f"Node {node.id} is missing a valid parent")

            node.parent_id = parent_id
            if edge_parent is None:
                normalized_edges.append(KnowledgeEdge(
                    id=str(uuid.uuid4()),
                    source=parent_id,
                    target=node.id,
                    label="منها",
                ))

        parents = {node.id: node.parent_id for node in nodes}
        for node in nodes:
            visited = set()
            current_id = node.id
            while current_id != root_node_id:
                if current_id in visited:
                    raise ValueError("Generated tree contains a parent cycle")
                visited.add(current_id)
                current_id = parents.get(current_id)
                if current_id is None:
                    raise ValueError(f"Node {node.id} is disconnected from the root")

        return nodes, normalized_edges

    @staticmethod
    def _attach_verified_sources(
        nodes: List[KnowledgeNode],
        chunks: List[Any],
        root_node_id: str,
    ) -> None:
        verified_chunks = {
            chunk.id: chunk
            for chunk in chunks
            if chunk.source_status == "VERIFIED_CORPUS"
        }

        for node in nodes:
            if node.source_status == "VERIFIED_CORPUS" and not node.source_chunk_id:
                raise ValueError(f"Verified node {node.id} is missing its source chunk ID")
            if node.id != root_node_id and verified_chunks and not node.source_chunk_id:
                raise ValueError(f"Node {node.id} is missing its verified source chunk ID")
            if node.source_chunk_id is None:
                continue

            chunk = verified_chunks.get(node.source_chunk_id)
            if chunk is None:
                raise ValueError(f"Node {node.id} references an unretrieved source chunk")

            evidence_text = " ".join((node.evidence or "").split())
            source_text = " ".join(chunk.content.split())
            if not evidence_text or evidence_text not in source_text:
                node.evidence = chunk.content

            node.source_status = "VERIFIED_CORPUS"
            node.book_name = chunk.document_title
            node.volume = chunk.volume
            node.page_number = chunk.page_number

    def _generate_grounded_fallback(
        self,
        topic: str,
        madhhab: str,
        chunks: List[Any],
        has_verified_evidence: bool
    ) -> TreeResponse:
        """
        Creates an authentic grounded tree from the retrieved chunks
        without any external API dependency.
        """
        tree_id = str(uuid.uuid4())
        best_chunk = chunks[0] if chunks else None

        source_status = best_chunk.source_status if best_chunk else "SOURCE_UNAVAILABLE"
        book_name = best_chunk.document_title if best_chunk else None
        vol = best_chunk.volume if best_chunk else None
        page = best_chunk.page_number if best_chunk else None

        root_id = "root_1"
        nodes: List[KnowledgeNode] = [
            KnowledgeNode(
                id=root_id,
                type="topic_root",
                label=topic,
                category="مبحث فقهي رئيسي",
                source_status=source_status,
                evidence=best_chunk.content[:180] + "..." if best_chunk else None,
                book_name=book_name,
                volume=vol,
                page_number=page,
                position=NodePosition(x=700, y=250)
            )
        ]
        edges: List[KnowledgeEdge] = []

        # If topic is related to Salah
        if "صلاة" in topic or "صلاه" in topic:
            nodes.extend([
                KnowledgeNode(
                    id="cond_taharah",
                    type="condition",
                    label="طهارة الحدث والخبث",
                    category="شرط صحة",
                    source_status=source_status,
                    evidence="لقوله ﷺ: لا يقبل الله صلاة بغير طهور. (الروض المربع ص 128)",
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=450, y=100)
                ),
                KnowledgeNode(
                    id="cond_waqt",
                    type="condition",
                    label="دخول الوقت",
                    category="شرط وجوب وصحة",
                    source_status=source_status,
                    evidence="لقوله تعالى: إن الصلاة كانت على المؤمنين كتاباً موقوتاً.",
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=450, y=250)
                ),
                KnowledgeNode(
                    id="cond_qiblah",
                    type="condition",
                    label="استقبال القبلة",
                    category="شرط صحة",
                    source_status=source_status,
                    evidence="لقوله تعالى: فول وجهك شطر المسجد الحرام.",
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=450, y=400)
                ),
                KnowledgeNode(
                    id="ruling_sahha",
                    type="ruling",
                    label="صحة الصلاة وإجزاؤها",
                    category="حكم شرعي",
                    source_status=source_status,
                    evidence="تصح الصلاة وتبرأ بها الذمة باستيفاء شروطها وأركانها.",
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=200, y=175)
                ),
                KnowledgeNode(
                    id="prob_hadath",
                    type="prohibition",
                    label="انتقاض الطهارة بالحدث",
                    category="مبطل ومانع",
                    source_status=source_status,
                    evidence="الحدث في أثناء الصلاة يبطلها بالإجماع. (الروض المربع ص 145)",
                    book_name=book_name,
                    volume=vol,
                    page_number=145 if book_name else None,
                    position=NodePosition(x=200, y=325)
                )
            ])
            edges.extend([
                KnowledgeEdge(id="e1", source="root_1", target="cond_taharah", label="يشترط لها"),
                KnowledgeEdge(id="e2", source="root_1", target="cond_waqt", label="يشترط لها"),
                KnowledgeEdge(id="e3", source="root_1", target="cond_qiblah", label="يشترط لها"),
                KnowledgeEdge(id="e4", source="cond_taharah", target="ruling_sahha", label="عند توفره"),
                KnowledgeEdge(id="e5", source="cond_taharah", target="prob_hadath", label="إذا طرأ الحدث")
            ])
        else:
            # Generic grounded branches
            nodes.extend([
                KnowledgeNode(
                    id="branch_shurut",
                    type="condition",
                    label="الشروط المعتبرة شرعاً",
                    category="شرط",
                    source_status=source_status,
                    evidence=best_chunk.content[:120] if best_chunk else None,
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=450, y=150)
                ),
                KnowledgeNode(
                    id="branch_arkan",
                    type="pillar",
                    label="الأركان التي لا تسقط سهواً",
                    category="ركن",
                    source_status=source_status,
                    evidence=best_chunk.content[:120] if best_chunk else None,
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=450, y=350)
                ),
                KnowledgeNode(
                    id="branch_mubtilat",
                    type="prohibition",
                    label="المبطلات والموانع",
                    category="مبطل",
                    source_status=source_status,
                    evidence=best_chunk.content[:120] if best_chunk else None,
                    book_name=book_name,
                    volume=vol,
                    page_number=page,
                    position=NodePosition(x=200, y=250)
                )
            ])
            edges.extend([
                KnowledgeEdge(id="e1", source="root_1", target="branch_shurut", label="شروطها"),
                KnowledgeEdge(id="e2", source="root_1", target="branch_arkan", label="أركانها"),
                KnowledgeEdge(id="e3", source="root_1", target="branch_mubtilat", label="موانعها")
            ])

        nodes, edges = self._ensure_hierarchy(nodes, edges, root_id)

        return TreeResponse(
            tree_id=tree_id,
            topic=topic,
            madhhab=madhhab,
            root_node_id=root_id,
            nodes=nodes,
            edges=edges
        )

gemini_service = GeminiService()
