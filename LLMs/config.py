# LLMs/config.py
from LLMs.structured_output_schemas import (
    InitialClassification,
    GoalClassification,
    SetGoalAnalysis,
    GoalSetData,
    LanguageCorrection,
    LanguageCheck,
    Translation,
    Translations,
    DummyClass,
    Schedule,
    Planning,
    GoalAssessment,
    GoalInstanceAssessment,
    LanguageCheck,
    GoalID,
    UpdatedGoalData,
    DiaryHeader,
    Reminders,
    Response,
    WassupSchema,
    CompactSchedule,
    CompactPlanning,
    LibraryNote,
)
from LLMs.prompts_templates import (
    dummy_template,
    initial_classification_template,
    goal_classification_template,
    goal_valuation_template,
    recurring_goal_valuation_template,
    recurring_goal_split_template,
    translation_template,
    translations_template,
    goal_setting_analysis_template,
    language_correction_template,
    translation_template,
    recurring_schedule_template,
    one_time_schedule_template,
    language_check_template,
    find_goal_id_template,
    prepare_goal_changes_template,
    diary_header_template,
    reminder_setting_template,
    other_template,
    wassup_flow_template,
    compact_one_time_template,
    compact_recurring_template,
    grandpa_quote_template,
    library_note_template,
)

from langchain_openai import ChatOpenAI
from utils.environment_vars import ENV_VARS
import logging

logger = logging.getLogger(__name__)

# Flag for sending debug logger in chat
shared_state = {"transparant_mode": False}


# Initialize LLMs and temperatures
LOW = 0.2
MID = 0.7
HIGH = 1.2

# Every chat step uses this OpenRouter preset. Change the preset at openrouter.ai,
# not the model slug here.
_OPENROUTER_MODEL = "@preset/manon-fast"
_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
# require_parameters skips providers that silently drop response_format.
# The same flag 404s tool calls: after filtering, no endpoint advertises every
# tool parameter. Tool clients use the same preset without the flag.
_OPENROUTER_PROVIDER = {"provider": {"require_parameters": True}}


def _openrouter_llm(*, tools: bool = False) -> ChatOpenAI:
    if not ENV_VARS.OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is required. Every LLM step uses OpenRouter "
            f"{_OPENROUTER_MODEL}."
        )
    kwargs = {
        "model_name": _OPENROUTER_MODEL,
        "base_url": _OPENROUTER_BASE_URL,
        "api_key": ENV_VARS.OPENROUTER_API_KEY,
        "temperature": 1,
    }
    if not tools:
        kwargs["extra_body"] = _OPENROUTER_PROVIDER
    return ChatOpenAI(**kwargs)


llms = {
    "openrouter_fast": _openrouter_llm(),
    "openrouter_tools": _openrouter_llm(tools=True),
}
logger.info(
    f"✅ OpenRouter LLMs created: {list(llms)} model={_OPENROUTER_MODEL}"
)

# Centralized Chain Configuration
chain_configs = {
    "dummy_chain_name": {
        "template": dummy_template,
        "schema": DummyClass,
        "llm": llms["openrouter_fast"],
    },
    "initial_classification": {
        "template": initial_classification_template,
        "schema": InitialClassification,
        "llm": llms["openrouter_fast"],
    },
    "goal_classification": {
        "template": goal_classification_template,
        "schema": GoalClassification,
        "llm": llms["openrouter_fast"],
    },
    "goal_classification_smart": {
        "template": goal_classification_template,
        "schema": GoalClassification,
        "llm": llms["openrouter_fast"],
    },
    "goal_setting_analysis": {
        "template": goal_setting_analysis_template,
        "schema": SetGoalAnalysis,
        "llm": llms["openrouter_fast"],
    },
    "goal_setting_analysis_smart": {
        "template": goal_setting_analysis_template,
        "schema": SetGoalAnalysis,
        "llm": llms["openrouter_fast"],
    },
    "goal_valuation": {
        "template": goal_valuation_template,
        "schema": GoalAssessment,
        "llm": llms["openrouter_fast"],
    },
    "goal_valuation_smart": {
        "template": goal_valuation_template,
        "schema": GoalAssessment,
        "llm": llms["openrouter_fast"],
    },
    "recurring_goal_valuation": {
        "template": recurring_goal_valuation_template,
        "schema": GoalInstanceAssessment,
        "llm": llms["openrouter_fast"],
    },
    "recurring_goal_valuation_smart": {
        "template": recurring_goal_valuation_template,
        "schema": GoalInstanceAssessment,
        "llm": llms["openrouter_fast"],
    },
     "schedule_goal": {
        "template": one_time_schedule_template,
        "schema": Schedule,
        "llm": llms["openrouter_fast"],
    },
     "schedule_goal_smart": {
        "template": one_time_schedule_template,
        "schema": Schedule,
        "llm": llms["openrouter_fast"],
    },
     "schedule_goals": {
        "template": recurring_schedule_template,
        "schema": Planning,
        "llm": llms["openrouter_fast"],
    },
     "schedule_goals_smart": {
        "template": recurring_schedule_template,
        "schema": Planning,
        "llm": llms["openrouter_fast"],
    },
    "language_correction": {
        "template": language_correction_template,
        "schema": LanguageCorrection,
        "llm": llms["openrouter_fast"],
    },
    "translations": {
        "template": translations_template,
        "schema": Translations,
        "llm": llms["openrouter_fast"],
    },
    "translation": {
        "template": translation_template,
        "schema": Translation,
        "llm": llms["openrouter_fast"],
    },
    "language_check": {
        "template": language_check_template,
        "schema": LanguageCheck,
        "llm": llms["openrouter_fast"],
    },
    "find_goal_id": {
        "template": find_goal_id_template,
        "schema": GoalID,
        "llm": llms["openrouter_fast"],
    },
    "prepare_goal_changes": {
        "template": prepare_goal_changes_template,
        "schema": UpdatedGoalData,
        "llm": llms["openrouter_fast"],
    },
    "diary_header": {
        "template": diary_header_template,
        "schema": DiaryHeader,
        "llm": llms["openrouter_fast"],
    },
    "reminder_setting": {
        "template": reminder_setting_template,
        "schema": Reminders,
        "llm": llms["openrouter_fast"],
    },
    "other": {
        "template": other_template,
        "schema": Response,
        "llm": llms["openrouter_fast"],
    },
    "other_plus": {
        "template": other_template,
        "schema": Response,
        "llm": llms["openrouter_fast"],
    },
    "wassup_flow_1": {
        "template": wassup_flow_template,
        "schema": WassupSchema,
        "llm": llms["openrouter_fast"],
    },
    # Compact pipeline: combined valuation + scheduling in one call
    "compact_schedule": {
        "template": compact_one_time_template,
        "schema": CompactSchedule,
        "llm": llms["openrouter_fast"],
    },
    "compact_schedule_smart": {
        "template": compact_one_time_template,
        "schema": CompactSchedule,
        "llm": llms["openrouter_fast"],
    },
    "compact_planning": {
        "template": compact_recurring_template,
        "schema": CompactPlanning,
        "llm": llms["openrouter_fast"],
    },
    "compact_planning_smart": {
        "template": compact_recurring_template,
        "schema": CompactPlanning,
        "llm": llms["openrouter_fast"],
    },
    "grandpa_quote": {
        "template": grandpa_quote_template,
        "schema": Response,
        "llm": llms["openrouter_fast"],
    },
    "library_note": {
        "template": library_note_template,
        "schema": LibraryNote,
        "llm": llms["openrouter_fast"],
    },

}

# Diagnostic: log which LLM the grandpa_quote chain resolved to
_gq_llm = chain_configs["grandpa_quote"]["llm"]
logger.info(f"🔍 grandpa_quote LLM resolved to: model={_gq_llm.model_name}, base_url={getattr(_gq_llm, 'openai_api_base', 'default')}")


def _llm_base_url(llm) -> str:
    return str(getattr(llm, "openai_api_base", None) or getattr(llm, "base_url", None) or "")


def _bind_structured_output(llm, schema):
    """Bind schema; OpenRouter gets json_schema so response_format is actually sent."""
    kwargs = {"include_raw": True}
    if "openrouter.ai" in _llm_base_url(llm):
        kwargs["method"] = "json_schema"
    return llm.with_structured_output(schema, **kwargs)


# Function to create chains
def create_chain(config):
    schema = config.get("schema")
    llm = config["llm"]
    chain = {
        "template": config["template"],
        "schema": schema,
    }

    if schema is not None:
        chain["chain"] = _bind_structured_output(llm, schema)
        fallback_llm = config.get("fallback_llm")
        if fallback_llm is not None and fallback_llm is not llm:
            chain["fallback_chain"] = _bind_structured_output(fallback_llm, schema)
    else:
        chain["chain"] = llm.ainvoke

    return chain


# Generate Chains Dynamically
chains = {name: create_chain(config) for name, config in chain_configs.items()}