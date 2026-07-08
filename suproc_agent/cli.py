import argparse
import yaml
import sys
import logging
from pathlib import Path
from suproc_agent.llm import LLMWrapper
from suproc_agent.orchestrator import run_orchestrator

# Configure logging
logging.basicConfig(level=logging.WARNING, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("suproc_agent.cli")

CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def main():
    config = load_config()
    
    parser = argparse.ArgumentParser(description="Suproc Local Agentic Search, Matching & Verification CLI")
    parser.add_argument("query", type=str, help="Natural language search request prompt")
    parser.add_argument("--model", type=str, default=config.get("model", "qwen3:4b"), help="Ollama model to use")
    parser.add_argument("--top-k", type=int, default=3, help="Number of matching results to recommend")
    
    args = parser.parse_args()
    
    ollama_url = config.get("ollama_url", "http://localhost:11434")
    fallback_model = config.get("fallback_model", "qwen3:1.7b")
    
    # Initialize LLM wrapper
    llm = LLMWrapper(ollama_url=ollama_url, model_name=args.model, fallback_model=fallback_model)
    
    try:
        report = run_orchestrator(args.query, llm, top_k=args.top_k)
        
        # Pretty-print report
        print("=================================================================================")
        print("                 SUPROC AI AGENT EXECUTION REPORT")
        print("=================================================================================")
        print(f"INTERPRETED REQUIREMENT: {report.interpreted_requirement}")
        print("---------------------------------------------------------------------------------")
        print("HARD CONSTRAINTS:")
        for k, v in report.hard_constraints.items():
            print(f"  - {k}: {v}")
        print("---------------------------------------------------------------------------------")
        print("PREFERENCES:")
        for k, v in report.preferences.items():
            print(f"  - {k}: {v}")
        print("---------------------------------------------------------------------------------")
        print("PLAN FOLLOWED:")
        for step in report.plan_followed:
            print(f"  {step}")
        print("---------------------------------------------------------------------------------")
        print("RECOMMENDED MATCHES:")
        if not report.recommended_matches:
            print("  No recommended matches found satisfying hard constraints.")
        else:
            for idx, match in enumerate(report.recommended_matches):
                ent = match["entity"]
                print(f"  [{idx + 1}] ID: {ent.get('id')} | Name: {ent.get('name', ent.get('title'))} | Score: {match['score']} pts")
                print(f"      Location: {ent.get('location')} | Certs: {ent.get('certifications')}")
                if "capacity" in ent:
                    print(f"      Capacity: {ent.get('capacity')} units/month | Delivery: {ent.get('max_delivery_days')} days")
                else:
                    print(f"      Rate: ${ent.get('hourly_rate')}/hr | Availability: {ent.get('availability')}")
                    
        print("---------------------------------------------------------------------------------")
        print("MATCH-SCORE BREAKDOWN:")
        for match in report.recommended_matches:
            ent = match["entity"]
            breakdown = match["score_breakdown"]
            print(f"  Entity: {ent.get('id')} ({ent.get('name', ent.get('title'))}) -> Total: {breakdown['total_score']} pts")
            for comp_name, comp in breakdown["components"].items():
                print(f"    - {comp_name.replace('_', ' ').capitalize()}: {comp['points']} pts (Weight: {comp['weight']}%)")
                print(f"      Evidence: {comp['evidence']}")
                
        print("---------------------------------------------------------------------------------")
        print("CONSTRAINTS CHECKED:")
        for cc in report.constraints_checked:
            print(f"  - {cc}")
        print("---------------------------------------------------------------------------------")
        print("MISSING INFORMATION:")
        if not report.missing_information:
            print("  None")
        else:
            for mi in report.missing_information:
                print(f"  - {mi}")
        print("---------------------------------------------------------------------------------")
        print("RISKS / UNCERTAINTIES:")
        if not report.risks_or_uncertainties:
            print("  None")
        else:
            for risk in report.risks_or_uncertainties:
                print(f"  - {risk}")
        print("---------------------------------------------------------------------------------")
        print(f"RECOMMENDED NEXT ACTION: {report.recommended_next_action}")
        print("---------------------------------------------------------------------------------")
        print("DRAFT OUTREACH MESSAGE:")
        print(report.draft_outreach_message)
        print("---------------------------------------------------------------------------------")
        print(f"VALIDATION STATUS: {report.validation_status}")
        print(f"CORRECTION ATTEMPTS RUN: {report.correction_attempts}")
        print(f"HUMAN APPROVAL REQUIRED: {'YES (Awaiting user approval)' if report.requires_human_approval else 'NO'}")
        print("=================================================================================")
        
    except Exception as e:
        logger.error(f"Execution failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
