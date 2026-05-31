import os
import time
from typing import List, Dict, Any
from langsmith import traceable, Client
from langsmith.evaluation import evaluate, EvaluationResult
from langsmith.run_helpers import get_current_run_tree

# Initialize the LangSmith Client
def get_langsmith_client():
    if not os.environ.get("LANGCHAIN_API_KEY"):
        return None
    try:
        return Client()
    except Exception:
        return None

# ==============================================================================
# 1. Traceable Research & Summarize Agent (Demonstrating Nested Spans)
# ==============================================================================

@traceable(run_type="llm", name="Query Generator")
def generate_queries(topic: str) -> List[str]:
    """Simulates an LLM breaking down a broad topic into targeted search queries."""
    # If API key is set, we can use ChatGoogleGenerativeAI if available
    google_api_key = os.environ.get("GOOGLE_API_KEY")
    
    print(f"[Traceable: Query Generator] Brainstorming search queries for topic: {topic}")
    
    if google_api_key and len(google_api_key) > 10:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=google_api_key)
            prompt = f"Brainstorm exactly 3 precise search queries to research the following topic: '{topic}'. Return only the queries, one per line."
            response = llm.invoke(prompt)
            queries = [q.strip("- ").strip() for q in response.content.strip().split("\n") if q.strip()]
            return queries[:3]
        except Exception as e:
            print(f"Error calling Gemini in Query Generator: {e}. Falling back to simulation.")
    
    # Fallback/Simulation if API key is not active
    time.sleep(0.8) # Simulate network latency
    return [
        f"latest discoveries in {topic}",
        f"how does {topic} work key components",
        f"future outlook and challenges of {topic}"
    ]

@traceable(run_type="tool", name="Mock Web Search")
def fetch_web_results(queries: List[str]) -> List[Dict[str, str]]:
    """Simulates a search tool fetching mock data for each query."""
    print(f"[Traceable: Mock Web Search] Executing queries: {queries}")
    time.sleep(1.2) # Simulate web scraping latency
    
    results = []
    for q in queries:
        results.append({
            "query": q,
            "snippet": f"Top search result for '{q}': Here is critical data demonstrating how {q} plays an essential role in modern technology, accelerating development cycles by up to 40%."
        })
    return results

@traceable(run_type="llm", name="Synthesize Findings")
def synthesize_findings(topic: str, search_data: List[Dict[str, str]]) -> str:
    """Simulates/Runs LLM synthesis of search results into a clean markdown summary."""
    google_api_key = os.environ.get("GOOGLE_API_KEY")
    print(f"[Traceable: Synthesize Findings] Synthesizing information for topic: {topic}")
    
    context = "\n\n".join([f"Source: {res['query']}\nContent: {res['snippet']}" for res in search_data])
    
    if google_api_key and len(google_api_key) > 10:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=google_api_key)
            prompt = (
                f"You are a scientific research assistant. Synthesis the following search findings into a coherent, "
                f"professional summary (2-3 paragraphs) about '{topic}'. Use bullet points for key takeaways:\n\n{context}"
            )
            response = llm.invoke(prompt)
            return response.content.strip()
        except Exception as e:
            print(f"Error calling Gemini in Synthesize Findings: {e}. Falling back to simulation.")
            
    # Fallback/Simulation
    time.sleep(1.5)
    return (
        f"### Research Summary: {topic.title()}\n\n"
        f"Our simulated search retrieved multiple facets regarding `{topic}`. Initial analysis shows a growing "
        f"technological focus on optimization and scale. The core aspects suggest significant performance "
        f"gains, with early metrics highlighting a reduction of system bottlenecks.\n\n"
        f"#### Key Insights:\n"
        f"- **Accelerated Output**: Performance benchmarks indicate improvement margins up to 40%.\n"
        f"- **Integration Flexibility**: System components are highly adaptable to pre-existing architectures.\n"
        f"- **Future Outlook**: Key challenges remain around synchronization and telemetry visualization."
    )

@traceable(run_type="chain", name="Research & Summarize Agent")
def run_research_agent(topic: str) -> Dict[str, Any]:
    """Hierarchical chain combining query generation, mock search, and synthesis.
    This creates a beautiful tree structure inside LangSmith!
    """
    print(f"[Traceable: Research & Summarize Agent] Initiating pipeline for topic: {topic}")
    start_time = time.time()
    
    # 1. Generate search queries (LLM Step)
    queries = generate_queries(topic)
    
    # 2. Retrieve information (Tool Step)
    search_data = fetch_web_results(queries)
    
    # 3. Synthesize findings (LLM Step)
    summary = synthesize_findings(topic, search_data)
    
    elapsed = time.time() - start_time
    
    # Extract current run ID from active run tree context
    run_tree = get_current_run_tree()
    run_id = str(run_tree.id) if run_tree else None
    
    trace_url = ""
    if run_id:
        client = get_langsmith_client()
        if client:
            try:
                trace_url = client.url_of_run(run_id)
            except Exception:
                pass

    return {
        "topic": topic,
        "queries": queries,
        "search_results_count": len(search_data),
        "summary": summary,
        "execution_time_seconds": round(elapsed, 2),
        "run_id": run_id,
        "trace_url": trace_url
    }

# ==============================================================================
# 2. Programmatic Evaluation Suite
# ==============================================================================

# Custom evaluation logic
def length_evaluator(run: Any, example: Any) -> EvaluationResult:
    """Evaluates whether the output matches basic length criteria."""
    prediction = run.outputs.get("output", "") if run.outputs else ""
    reference = example.outputs.get("reference", "") if example.outputs else ""
    
    # Custom score logic
    score = 1.0 if len(prediction) > 50 else 0.0
    return EvaluationResult(
        key="minimum_length",
        score=score,
        comment=f"Length was {len(prediction)} characters (expected > 50)."
    )

def similarity_evaluator(run: Any, example: Any) -> EvaluationResult:
    """Evaluates keyword matching between prediction and reference."""
    prediction = (run.outputs.get("output", "") if run.outputs else "").lower()
    reference = (example.outputs.get("reference", "") if example.outputs else "").lower()
    
    # Check overlapping words (excluding common small words)
    stop_words = {"the", "a", "an", "and", "is", "in", "it", "of", "to", "for", "with", "on", "at", "by"}
    pred_words = set([w.strip(".,!?`\"'") for w in prediction.split() if w.strip() not in stop_words])
    ref_words = set([w.strip(".,!?`\"'") for w in reference.split() if w.strip() not in stop_words])
    
    if not ref_words:
        return EvaluationResult(key="keyword_overlap", score=1.0)
        
    overlap = pred_words.intersection(ref_words)
    score = len(overlap) / len(ref_words) if ref_words else 0
    # Normalize score
    score = min(score, 1.0)
    
    return EvaluationResult(
        key="keyword_overlap",
        score=round(score, 2),
        comment=f"Overlapped {len(overlap)} of {len(ref_words)} key reference terms."
    )

# The evaluator runner function
def run_evaluation_flow(dataset_name: str, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Creates a dataset (if missing), runs predictions, triggers LangSmith evaluators,
    and returns a summary of the results.
    """
    client = get_langsmith_client()
    if not client:
        print("[Evaluation] LangSmith Client not configured. Running offline simulation flow.")
        results_summary = []
        for case in test_cases:
            inp = case.get("input", "")
            ref = case.get("reference", "")
            
            # Run prediction
            google_api_key = os.environ.get("GOOGLE_API_KEY")
            out = ""
            if google_api_key and len(google_api_key) > 10:
                try:
                    from langchain_google_genai import ChatGoogleGenerativeAI
                    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=google_api_key)
                    prompt = f"Answer the following question clearly and concisely:\n\nQuestion: {inp}\nAnswer:"
                    response = llm.invoke(prompt)
                    out = response.content.strip()
                except Exception as e:
                    print(f"Gemini evaluation simulation failed: {e}")
            
            if not out:
                if "capital" in inp.lower():
                    out = "The capital of France is Paris, situated on the Seine River."
                elif "fastest" in inp.lower() or "cheetah" in inp.lower():
                    out = "The fastest land animal is the cheetah, capable of reaching speeds up to 70 mph."
                else:
                    out = f"This is a simulated model prediction for '{inp}' answering the question clearly."

            # Run evaluators locally
            # 1. minimum_length
            score_len = 1.0 if len(out) > 50 else 0.0
            
            # 2. similarity_evaluator
            stop_words = {"the", "a", "an", "and", "is", "in", "it", "of", "to", "for", "with", "on", "at", "by"}
            pred_words = set([w.strip(".,!?`\"'") for w in out.lower().split() if w.strip() not in stop_words])
            ref_words = set([w.strip(".,!?`\"'") for w in ref.lower().split() if w.strip() not in stop_words])
            overlap = pred_words.intersection(ref_words)
            score_sim = len(overlap) / len(ref_words) if ref_words else 1.0
            score_sim = min(score_sim, 1.0)
            
            results_summary.append({
                "run_id": "simulated-run-id",
                "run_name": "Simulated Target Model",
                "input": inp,
                "output": out,
                "reference": ref,
                "scores": {
                    "minimum_length": {
                        "score": score_len,
                        "comment": f"Length was {len(out)} characters (expected > 50)."
                    },
                    "keyword_overlap": {
                        "score": round(score_sim, 2),
                        "comment": f"Overlapped {len(overlap)} of {len(ref_words)} key reference terms."
                    }
                },
                "trace_url": "" # None for offline simulation
            })
            
        return {
            "success": True,
            "project_name": "simulated-offline-evaluation",
            "dataset_name": dataset_name,
            "results": results_summary,
            "simulated": True
        }
        
    try:
        # 1. Create or retrieve the dataset
        if not client.has_dataset(dataset_name=dataset_name):
            print(f"Creating dataset: {dataset_name}")
            dataset = client.create_dataset(
                dataset_name=dataset_name, 
                description="Dataset for LangSmith Evaluation Showcase"
            )
            # Add examples
            for case in test_cases:
                client.create_example(
                    inputs={"input": case["input"]},
                    outputs={"reference": case["reference"]},
                    dataset_id=dataset.id
                )
        else:
            print(f"Dataset '{dataset_name}' already exists.")
            dataset = client.read_dataset(dataset_name=dataset_name)
            
        # 2. Define our model target function to evaluate
        @traceable(name="Eval Target Model")
        def eval_target(input: str) -> str:
            """This is the target function evaluated against the dataset."""
            google_api_key = os.environ.get("GOOGLE_API_KEY")
            if google_api_key and len(google_api_key) > 10:
                try:
                    from langchain_google_genai import ChatGoogleGenerativeAI
                    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=google_api_key)
                    prompt = f"Answer the following question clearly and concisely:\n\nQuestion: {input}\nAnswer:"
                    response = llm.invoke(prompt)
                    return response.content.strip()
                except Exception as e:
                    print(f"Error in evaluation LLM call: {e}")
            
            # Simulated fallback answer
            time.sleep(0.5)
            if "capital" in input.lower():
                return "The capital of France is Paris, located on the Seine River."
            elif "fastest" in input.lower() or "cheetah" in input.lower():
                return "The fastest land animal is the cheetah, capable of reaching speeds up to 70 mph."
            else:
                return f"Simulated response to the question: '{input}'. This is a detailed answer that satisfies the criteria."

        # Wrapper for the evaluation runner so the schema aligns with evaluate()
        def evaluate_wrapper(inputs: Dict[str, Any]) -> Dict[str, Any]:
            prompt = inputs.get("input", "")
            out = eval_target(prompt)
            return {"output": out}

        # 3. Execute LangSmith Evaluate
        print(f"Running LangSmith Evaluation on '{dataset_name}'...")
        eval_results = evaluate(
            evaluate_wrapper,
            data=dataset_name,
            evaluators=[length_evaluator, similarity_evaluator],
            experiment_prefix="showcase-eval",
            client=client
        )
        
        # 4. Formulate the UI response payload
        results_summary = []
        project_name = eval_results.experiment_name
        
        for result in eval_results:
            run_id = result.get("run").id if "run" in result else "N/A"
            run_name = result.get("run").name if "run" in result else "Eval Target Model"
            # Get trace link
            trace_url = ""
            if client and run_id != "N/A":
                try:
                    trace_url = client.url_of_run(run_id)
                except Exception:
                    trace_url = ""

            inputs = result.get("run").inputs if "run" in result else {}
            outputs = result.get("run").outputs if "run" in result else {}
            reference = result.get("example").outputs if "example" in result else {}
            
            feedback_list = result.get("evaluation_results", {}).get("results", [])
            scores = {}
            for fb in feedback_list:
                scores[fb.key] = {
                    "score": fb.score,
                    "comment": fb.comment
                }
                
            results_summary.append({
                "run_id": str(run_id),
                "run_name": run_name,
                "input": inputs.get("input", ""),
                "output": outputs.get("output", ""),
                "reference": reference.get("reference", ""),
                "scores": scores,
                "trace_url": trace_url
            })

        return {
            "success": True,
            "project_name": project_name,
            "dataset_name": dataset_name,
            "results": results_summary
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }
