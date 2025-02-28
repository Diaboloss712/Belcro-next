# A2A vs MCP: 공식 정의 및 차이점

**출처:** Google Cloud (2025년 4월), IBM, Auth0

## 핵심 요약

```
MCP (Model Context Protocol)
└─ Agent가 Tools/Data에 접근하는 방법
   예: Agent → MCP → Database/API/Context7

A2A (Agent2Agent Protocol)
└─ Agent가 다른 Agent와 협업하는 방법
   예: Client Agent → A2A → Remote Agent
```

## MCP (Model Context Protocol)

### 정의

> "MCP serves as a **standardization layer** for AI applications to communicate effectively with **external services**, such as APIs, data sources, predefined functions and other tools."
> 
> — IBM

### 목적

- **단일 Agent의 능력 확장**
- Tool, Database, API 등 외부 리소스 접근
- 표준화된 인터페이스 제공

### 구조

```
┌─────────────┐
│   Agent     │
└──────┬──────┘
       │ MCP
       ↓
┌─────────────┐
│ MCP Server  │
├─────────────┤
│ • Tools     │
│ • Resources │
│ • Prompts   │
└─────────────┘
```

### 예시

```python
# MCP Client in Agent
from mcp import ClientSession

async with session.call_tool("search_database", {
    "query": "user data"
}) as result:
    data = result.content
```

**실제 사용:**
- Claude Desktop → MCP Server (파일 시스템, Git 등)
- Context7 Agent → Context7 MCP Server (코드베이스 검색)

### 특징

- **1:N 관계**: 하나의 Agent가 여러 Tool 사용
- **Tool 명세**: MCP Server가 제공하는 Tool 목록
- **동기적**: Agent가 Tool 호출 → 결과 대기

## A2A (Agent-to-Agent Protocol)

### 정의

> "The Agent2Agent (A2A) protocol is a **communication protocol** for AI agents, allowing **interoperability** between AI agents from varied providers or those built using different AI agent frameworks."
> 
> — IBM

### 목적

- **Agent 간 협업**
- 작업 위임 및 조율
- Multi-Agent 시스템 구축

### 구조

```
┌─────────────────┐
│  Client Agent   │ ← 작업 조율
└────────┬────────┘
         │ A2A
    ┌────┴────┐
    ↓         ↓
┌─────────┐ ┌─────────┐
│ Remote  │ │ Remote  │
│ Agent 1 │ │ Agent 2 │
└─────────┘ └─────────┘
```

### Agent Card (Agent 명함)

```json
{
  "name": "Inventory Agent",
  "description": "재고 관리 전문",
  "version": "1.0.0",
  "endpoint": "https://api.store.com/agents/inventory",
  "capabilities": [
    "check_stock",
    "update_inventory",
    "predict_demand"
  ],
  "authentication": {
    "type": "oauth2",
    "scopes": ["inventory:read", "inventory:write"]
  }
}
```

### 통신 흐름

**Google A2A 문서:**

1. User asks the client agent to complete a complex task
2. Client agent realizes it needs help and breaks the job into smaller parts
3. It reviews other remote agents' cards to see who's best for which task
4. It sends requests to those remote agents, who get to work in parallel
5. They share progress, respond with outputs, or even ask follow-ups
6. The original agent pulls all the results together and delivers a final response

### 예시

```python
# A2A Client Agent
class OrderAgent:
    async def process_order(self, order):
        # 1. 재고 Agent에 확인 요청 (A2A)
        inventory = await self.call_remote_agent(
            "inventory_agent",
            task="check_stock",
            params={"product_id": order.product_id}
        )
        
        # 2. 결제 Agent에 처리 요청 (A2A)
        payment = await self.call_remote_agent(
            "payment_agent",
            task="process_payment",
            params={"amount": order.total}
        )
        
        # 3. 결과 통합
        return create_order_confirmation(inventory, payment)
```

### 특징

- **N:N 관계**: 여러 Agent가 서로 통신
- **Agent Card**: 능력 광고 (구현 세부사항 숨김)
- **비동기적**: 병렬 처리 가능
- **협업**: 작업 위임, 상태 공유, 결과 통합

## MCP vs A2A 비교

| 측면 | MCP | A2A |
|------|-----|-----|
| **목적** | Tool 접근 | Agent 협업 |
| **관계** | Agent ↔ Tool | Agent ↔ Agent |
| **비유** | 도구 사용 | 팀워크 |
| **통신** | Client → Server | Peer-to-Peer (조율자 있음) |
| **명세** | Tool 명세 (functions) | Agent 능력 (capabilities) |
| **예시** | DB 조회, API 호출 | 작업 위임, 결과 통합 |

## 상호 보완 관계

**Auth0 문서:**

> "Sometimes, these systems are blended:
> - Each agent in an A2A system might use MCP to call their own tools
> - Or, a single MCP-powered agent might spin up temporary agents to handle subtasks
> 
> But they solve different problems:
> - **MCP extends what a single agent can do**
> - **A2A expands how agents can collaborate**"

### 실제 활용 예시

```
┌──────────────────────────────┐
│     Client Agent             │
│  (Order Processing)          │
└──────────┬──────────┬────────┘
           │          │
           │ A2A      │ MCP
           ↓          ↓
    ┌──────────┐  ┌──────────┐
    │ Remote   │  │ Database │
    │ Agent    │  │ (Tool)   │
    │          │  └──────────┘
    │ (내부적으로)
    │  MCP 사용│
    │    ↓     │
    │ ┌──────┐ │
    │ │ API  │ │
    │ └──────┘ │
    └──────────┘
```

## Agent의 "지능"은 필수인가?

### A2A 공식 답변: **아니요!**

**Google 문서:**
> "Agent Cards advertise an agent's **capabilities and skills**, serving as a business card, résumé or LinkedIn profile"

**핵심:**
- Agent Card는 **"무엇을 할 수 있는가"**만 명시
- **"어떻게 구현되었는가"**는 숨김 (구현 세부사항)

### 예시: 함수형 vs LLM Agent

```python
# 함수형 Agent (단순) - A2A 가능!
class DataFetchAgent:
    capabilities = ["fetch_data", "transform_data"]
    
    async def execute(self, task):
        if task.action == "fetch_data":
            return await self.db.query(task.query)
        # 고정 로직만 있음

# LLM Agent (지능형) - A2A 가능!
class SmartAnalysisAgent:
    capabilities = ["analyze_data", "generate_insights"]
    
    async def execute(self, task):
        # LLM이 전략 결정
        strategy = await self.llm.decide(task)
        result = await self.process(strategy)
        return result
```

**둘 다 A2A 프로토콜을 사용할 수 있습니다!**

A2A는 통신 방법만 정의:
```json
// A2A 메시지 (HTTP + JSON)
{
  "task_id": "123",
  "action": "fetch_data",
  "params": {"query": "..."}
}
```

## Belcro 프로젝트에서의 활용

### 현재 구조

```
1. MCP 사용:
   Context7 Agent → Context7 MCP Server
   └─ Tool: search_code, find_patterns 등

2. A2A 패턴 (프로토콜 미사용):
   Supervisor → RAG Agent → Code Agent
   └─ LangGraph로 조율 (A2A 프로토콜 X)
```

### A2A 프로토콜로 업그레이드하려면?

#### 1. Agent Card 생성

```json
// rag_agent_card.json
{
  "name": "RAG Specialist",
  "description": "Bootstrap/React/Tailwind 문서 검색",
  "version": "1.0.0",
  "endpoint": "http://localhost:8000/agents/rag",
  "capabilities": [
    "search_bootstrap_docs",
    "search_react_docs",
    "search_tailwind_docs"
  ],
  "modalities": ["text"],
  "authentication": {
    "type": "api_key"
  }
}
```

#### 2. A2A 서버 구현

```python
# backend/api/a2a_server.py
from fastapi import APIRouter

router = APIRouter(prefix="/agents")

@router.post("/rag")
async def rag_agent_endpoint(request: A2ARequest):
    """A2A 프로토콜 호환 엔드포인트"""
    
    # A2A Task 처리
    task = request.task
    
    if task.action == "search_bootstrap_docs":
        docs = await rag_agent.execute({
            "query": task.params["query"]
        })
        
        # A2A 응답 형식
        return A2AResponse(
            task_id=task.id,
            status="completed",
            artifacts=[{
                "type": "documents",
                "content": docs
            }]
        )
```

#### 3. A2A Client 구현

```python
# backend/services/a2a_client.py
import httpx

class A2AClient:
    async def call_agent(self, agent_card_url: str, task: dict):
        # 1. Agent Card 로드
        card = await self.load_agent_card(agent_card_url)
        
        # 2. A2A 요청 전송
        async with httpx.AsyncClient() as client:
            response = await client.post(
                card["endpoint"],
                json={
                    "task": task,
                    "client": "belcro_supervisor"
                },
                headers={
                    "Authorization": f"Bearer {self.api_key}"
                }
            )
            
            return response.json()
```

### 하지만 현재는 불필요!

**이유:**
- 모든 Agent가 같은 프로세스에 있음 (단일 FastAPI 앱)
- LangGraph로 충분히 조율 가능
- A2A는 **분산 시스템**에 유용

**A2A가 필요한 경우:**
- ✅ 외부 회사의 Agent와 연동
- ✅ 서로 다른 서버/클라우드의 Agent
- ✅ Agent Marketplace 구축
- ❌ 단일 앱 내 Agent 조율 (현재)

## MCP의 Tool 선택은 지능적인가?

### 답: **아니요, 명세를 따르는 것입니다.**

```python
# MCP Server 명세
{
  "tools": [
    {
      "name": "search_code",
      "description": "코드베이스에서 코드 검색",
      "parameters": {
        "query": "string",
        "max_results": "number"
      }
    },
    {
      "name": "find_patterns",
      "description": "코드 패턴 찾기",
      "parameters": {
        "pattern": "string"
      }
    }
  ]
}

# MCP Client
# LLM이 명세를 보고 Tool 선택 (지능적)
# OR
# 개발자가 하드코딩 (비지능적)
await session.call_tool("search_code", {"query": "..."})
```

**Tool 선택 주체:**
- **Option 1**: LLM이 선택 (Claude, GPT)
  ```
  User: "코드에서 버튼 찾아줘"
  LLM: "search_code tool을 써야겠다"
  ```

- **Option 2**: 개발자가 하드코딩
  ```python
  # 항상 search_code만 호출
  result = await mcp.call_tool("search_code", params)
  ```

**현재 Context7Agent:**
- 하드코딩된 Tool 호출 (비지능적)
- LLM 추가하면 지능적으로 Tool 선택 가능

## 결론

### A2A 정의 (공식)

✅ Agent 간 통신 프로토콜
✅ 구현 방법 무관 (LLM 선택사항)
✅ 능력 광고 (Agent Card)
✅ 협업 및 작업 위임

❌ "지능적 Agent" 요구 없음
❌ LLM 필수 아님
❌ 특정 프레임워크 강제 없음

### MCP vs A2A

- **MCP**: Agent **혼자** 더 많은 일을 할 수 있게
- **A2A**: Agent **같이** 더 큰 일을 할 수 있게

### Belcro 프로젝트

**현재:**
- MCP 사용: Context7 Agent → Context7 Server ✓
- A2A 패턴: LangGraph로 Agent 조율 ⚠️ (프로토콜 X)

**권장:**
- 현재 구조 유지 (단일 앱이므로 A2A 프로토콜 불필요)
- 나중에 외부 Agent 연동 시 A2A 프로토콜 추가

### 사용자님의 통찰

**정확한 부분:**
- ✅ Agent 간 통신이 A2A의 핵심
- ✅ 실무에서는 보통 LLM Agent 사용

**오해된 부분:**
- ❌ A2A = 지능적 Agent 필수 (공식 정의와 다름)

**하지만:**
- 실용적으로는 사용자님 생각이 옳습니다!
- 대부분의 A2A 사용 사례는 LLM Agent입니다

## 참고 자료

- [Google A2A 발표](https://developers.googleblog.com/en/a2a-a-new-era-of-agent-interoperability/)
- [IBM - What is A2A](https://www.ibm.com/think/topics/agent2agent-protocol)
- [Auth0 - MCP vs A2A](https://auth0.com/blog/mcp-vs-a2a/)
- [A2A GitHub](https://github.com/a2aproject/A2A)
