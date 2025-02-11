"""
Context7 Agent - 肄붾뱶踰좎씠??寃??Agent

Context7 MCP ?쒕쾭瑜??몃? ?꾨줈?몄뒪濡??몄텧?섏뿬 肄붾뱶踰좎씠?ㅻ? 寃?됲빀?덈떎.
吏꾩젙??Agent 媛??듭떊(A2A)??援ы쁽?⑸땲??

LLM???ъ슜?섏뿬 吏?μ쟻?쇰줈:
- Tool ?좏깮 (search_code, find_patterns)
- 荑쇰━ 理쒖쟻??
- 寃곌낵 ?꾪꽣留?
"""

import asyncio
import json
import re
from pathlib import Path
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from .base import BaseAgent, AgentState
from backend.core import config as CFG


class Context7Agent(BaseAgent):
    """
    肄붾뱶踰좎씠??寃???꾨Ц Agent
    
    Responsibilities:
    - Context7 MCP ?쒕쾭瑜??몃? ?꾨줈?몄뒪濡??몄텧
    - ?ъ슜?먯쓽 湲곗〈 肄붾뱶踰좎씠?ㅼ뿉??愿??肄붾뱶 寃??
    - 寃??寃곌낵瑜??ㅻⅨ Agent媛 ?ъ슜?????덈룄濡??곹깭?????
    
    Dependencies:
    - Context7 MCP ?쒕쾭 (蹂꾨룄 ?꾨줈?몄뒪)
    - MCP Client (stdio or HTTP)
    
    Notes:
    - ??Agent???몃? ?꾨줈?몄뒪? ?듭떊?섎?濡?吏꾩젙??A2A?낅땲??
    - Context7???ㅼ튂?섏? ?딆? 寃쎌슦 graceful?섍쾶 ?ㅽ뙣?⑸땲??
    """
    
    @property
    def name(self) -> str:
        return "context7_specialist"
    
    @property
    def description(self) -> str:
        return "?ъ슜?먯쓽 肄붾뱶踰좎씠?ㅻ? 寃?됲븯??湲곗〈 肄붾뱶 ?⑦꽩怨?而⑦뀓?ㅽ듃瑜?李얠뒿?덈떎."
    
    def __init__(
        self,
        repo_path: str | None = None,
        enabled: bool = True,
        use_llm: bool = True,
        model: str = "gpt-3.5-turbo"
    ):
        """
        Args:
            repo_path: 寃?됲븷 肄붾뱶踰좎씠??寃쎈줈
            enabled: Context7 ?ъ슜 ?щ? (False硫??ㅽ궢)
            use_llm: LLM???ъ슜??吏?ν삎 Agent ?щ?
            model: ?ъ슜??LLM 紐⑤뜽 (湲곕낯: gpt-3.5-turbo - ???
        """
        self.repo_path = repo_path
        self.enabled = enabled
        self.use_llm = use_llm
        
        # LLM 珥덇린??(吏?ν삎 Agent)
        if self.use_llm:
            self.llm = ChatOpenAI(
                api_key=CFG.OPENAI_API_KEY,
                model=model,
                temperature=0.3  # ?쇨???Tool ?좏깮???꾪빐 ??쾶
            )
            self.parser = StrOutputParser()
        else:
            self.llm = None
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        Context7???듯빐 肄붾뱶踰좎씠??寃??
        
        Args:
            state: ?꾩옱 ?곹깭 (query ?꾩닔)
            
        Returns:
            codebase_context媛 異붽????곹깭
        """
        if not self.enabled:
            messages = state.get("messages", [])
            messages.append({
                "agent": self.name,
                "action": "skip",
                "content": "Context7 disabled"
            })
            return {
                **state,
                "codebase_context": None,
                "messages": messages
            }
        
        query = state.get("query", "")
        if not query:
            return {
                **state,
                "error": f"[{self.name}] Query is required"
            }
        
        try:
            if self.use_llm:
                # 吏?ν삎 Agent: LLM??Tool ?좏깮 諛?荑쇰━ 理쒖쟻??
                result = await self._intelligent_search(query, state)
            else:
                # ?⑥닚??Agent: 怨좎젙 濡쒖쭅
                result = await self._simple_search(query)
            
            messages = state.get("messages", [])
            messages.append({
                "agent": self.name,
                "action": "codebase_search",
                "content": f"Found {len(result.get('matches', []))} code matches",
                "mode": "intelligent" if self.use_llm else "simple"
            })
            
            return {
                **state,
                "codebase_context": result,
                "messages": messages
            }
        
        except Exception as e:
            messages = state.get("messages", [])
            messages.append({
                "agent": self.name,
                "action": "error",
                "content": f"Context7 search failed: {str(e)}"
            })
            
            return {
                **state,
                "codebase_context": None,
                "messages": messages
            }
    
    async def _intelligent_search(
        self,
        query: str,
        state: AgentState
    ) -> Dict[str, Any]:
        """
        LLM 湲곕컲 吏?ν삎 寃??
        
        1. RAG 寃곌낵 遺꾩꽍
        2. Tool ?좏깮 (search_code vs find_patterns)
        3. 荑쇰━ 理쒖쟻??
        4. 寃곌낵 ?꾪꽣留?
        """
        # RAG 寃곌낵 ?붿빟
        rag_docs = state.get("rag_docs", [])
        rag_summary = self._summarize_rag_results(rag_docs)
        
        # 1. LLM??Tool ?좏깮 諛?荑쇰━ 理쒖쟻??
        analysis = await self._analyze_query(query, rag_summary)
        
        # 2. MCP ?몄텧
        result = await self._call_context7_mcp(
            tool_name=analysis["tool"],
            query=analysis["optimized_query"],
            params=analysis.get("params", {})
        )
        
        # 3. 寃곌낵 ?꾪꽣留?(LLM??愿?⑥꽦 ?됯?)
        if result.get("matches"):
            filtered = await self._filter_results(result["matches"], query)
            result["matches"] = filtered
            result["total"] = len(filtered)
        
        return result
    
    async def _simple_search(self, query: str) -> Dict[str, Any]:
        """
        ?⑥닚 怨좎젙 濡쒖쭅 寃??
        """
        return await self._call_context7_mcp(
            tool_name="search_code",
            query=query,
            params={"max_results": 10}
        )
    
    def _summarize_rag_results(self, rag_docs: list) -> str:
        """RAG 寃곌낵 ?붿빟"""
        if not rag_docs:
            return "No RAG results"
        
        summaries = []
        for doc in rag_docs[:3]:  # ?곸쐞 3媛쒕쭔
            metadata = doc.metadata if hasattr(doc, 'metadata') else {}
            slug = metadata.get("slug", "unknown")
            summaries.append(f"- {slug}")
        
        return "\n".join(summaries)
    
    async def _analyze_query(
        self,
        query: str,
        rag_summary: str
    ) -> Dict[str, Any]:
        """
        LLM??荑쇰━瑜?遺꾩꽍?섏뿬 Tool ?좏깮 諛?理쒖쟻??
        """
        prompt = f"""You are a code search expert. Analyze the user query and decide:

1. Which tool to use:
   - "search_code": Search for code by keywords, function names, or logic
   - "find_patterns": Find code patterns, design patterns, or architectural patterns

2. Optimize the search query for the codebase (use English keywords)

User Query: {query}
RAG Results: {rag_summary}

Respond in JSON format:
{{
  "tool": "search_code" or "find_patterns",
  "optimized_query": "optimized search query in English",
  "reasoning": "brief explanation",
  "params": {{"max_results": 5-15}}
}}

JSON:"""
        
        response = await self.llm.ainvoke(prompt)
        content = response.content if hasattr(response, 'content') else str(response)
        
        try:
            analysis = json.loads(content)
            return analysis
        except json.JSONDecodeError:
            # Fallback
            return {
                "tool": "search_code",
                "optimized_query": query,
                "reasoning": "Failed to parse LLM response",
                "params": {"max_results": 10}
            }
    
    async def _filter_results(
        self,
        matches: list,
        query: str
    ) -> list:
        """
        LLM??寃곌낵瑜??꾪꽣留?(愿???녿뒗 肄붾뱶 ?쒓굅)
        """
        if len(matches) <= 5:
            return matches  # 寃곌낵媛 ?곸쑝硫??꾪꽣留??ㅽ궢
        
        # 留ㅼ묶 ?붿빟
        match_summaries = []
        for i, match in enumerate(matches[:20]):  # 理쒕? 20媛쒕쭔
            file_path = match.get("file", "unknown")
            snippet = match.get("content", "")[:100]  # 100?먮쭔
            match_summaries.append(f"{i}. {file_path}: {snippet}...")
        
        prompt = f"""Filter code search results by relevance to the user query.

User Query: {query}

Code Matches:
{chr(10).join(match_summaries)}

Return a JSON array of indices (0-based) for relevant matches only.
Keep only matches with relevance score >= 7/10.

Example: [0, 2, 5, 8]

JSON array:"""
        
        try:
            response = await self.llm.ainvoke(prompt)
            content = response.content if hasattr(response, 'content') else str(response)
            
            # JSON 異붿텧
            import re
            json_match = re.search(r'\[.*?\]', content, re.DOTALL)
            if json_match:
                indices = json.loads(json_match.group())
                return [matches[i] for i in indices if i < len(matches)]
        except Exception:
            pass
        
        # Fallback: ?곸쐞 10媛쒕쭔
        return matches[:10]
    async def _call_context7_mcp(
        self,
        tool_name: str,
        query: str,
        params: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        params = params or {}
        max_results = params.get("max_results", 10)
        return await asyncio.to_thread(
            self._local_code_search,
            tool_name,
            query,
            max_results
        )

    def _local_code_search(self, tool_name: str, query: str, max_results: int) -> Dict[str, Any]:
        repo = Path(self.repo_path or ".").resolve()
        if not repo.exists():
            return {
                "matches": [],
                "total": 0,
                "query": query,
                "tool": tool_name,
                "error": f"repo_path not found: {repo}",
            }

        exclude_dirs = {
            ".git", ".idea", ".vscode", "node_modules", ".venv", "venv",
            "__pycache__", "dist", "build", "target"
        }
        allowed_ext = {
            ".py", ".ts", ".tsx", ".js", ".jsx", ".java", ".kt", ".go", ".rs",
            ".md", ".json", ".yaml", ".yml", ".toml", ".env", ".sql"
        }

        query_tokens = [t for t in re.split(r"[\s,.:;(){}[\]<>/\\]+", query.lower()) if t]
        pattern_hints = {
            "singleton": re.compile(r"\b(class|object)\b.*\b(singleton|getinstance)\b", re.I),
            "factory": re.compile(r"\b(factory|create|builder)\b", re.I),
            "repository": re.compile(r"\brepository\b", re.I),
            "controller": re.compile(r"\b(controller|router|endpoint)\b", re.I),
            "async": re.compile(r"\b(async|await|coroutine|non-blocking)\b", re.I),
        }

        matches: list[dict[str, Any]] = []
        for path in repo.rglob("*"):
            if not path.is_file():
                continue
            if any(part in exclude_dirs for part in path.parts):
                continue
            if path.suffix.lower() not in allowed_ext:
                continue

            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            lower = text.lower()

            if tool_name == "find_patterns":
                score = 0.0
                for token in query_tokens:
                    if token in pattern_hints and pattern_hints[token].search(text):
                        score += 2.0
                    elif token in lower:
                        score += 1.0
                if score <= 0:
                    continue
                line_no, snippet = self._find_first_match_line(text, query_tokens)
            else:
                token_hits = sum(1 for token in query_tokens if token and token in lower)
                if token_hits == 0:
                    continue
                score = float(token_hits)
                line_no, snippet = self._find_first_match_line(text, query_tokens)

            matches.append({
                "file": str(path.relative_to(repo)),
                "line": line_no,
                "content": snippet,
                "score": score,
            })

        matches.sort(key=lambda m: m["score"], reverse=True)
        matches = matches[:max_results]

        return {
            "matches": matches,
            "total": len(matches),
            "query": query,
            "tool": tool_name,
            "optimized": bool(tool_name),
            "source": "local-fallback",
        }

    @staticmethod
    def _find_first_match_line(text: str, tokens: list[str]) -> tuple[int, str]:
        lines = text.splitlines()
        for idx, line in enumerate(lines, start=1):
            lower = line.lower()
            if any(token in lower for token in tokens):
                return idx, line.strip()[:240]
        return 1, (lines[0].strip()[:240] if lines else "")

