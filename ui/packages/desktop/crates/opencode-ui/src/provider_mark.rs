//! A provider's mark beside its name (Manage models), as Desktop's `ProviderModelIcon`
//! (`provider-group.tsx:23-47`).

use rune::Icon;
use rune_theme_opencode::provider_icons;

/// The mark for the provider of a row `key` ("provider:model"). A provider with no mark of its
/// own by id tries its id without a `console-` prefix, hyphens or suffix, then takes Desktop's
/// stand-in, its custom provider mark ([`CUSTOM`]).
/// Google AI Ultra plan mark (`packages/ui/src/assets/icons/provider/google-ai-plan.svg`, `opencode#67447`).
pub static GOOGLE_AI_PLAN: Icon = Icon {
    name: "google-ai-plan",
    view: 40.0,
    body: r#"<path d="M37 20.034C27.8809 20.5837 20.5808 27.8809 20.0326 37H19.966C19.4163 27.8809 12.1177 20.5837 3 20.034V19.9674C12.1191 19.4163 19.4163 12.1191 19.966 3H20.0326C20.5822 12.1191 27.8809 19.4163 37 19.9674V20.034Z" fill="currentColor"/>"#,
};

/// The icon drawn for a provider or maker id: `provider_icons::named`, except that Anthropic
/// always wears Claude's spark (the `claude-agent` mark) rather than its `A\` wordmark, so every
/// Claude model looks the same whichever provider serves it. A deliberate difference from Desktop.
pub fn named(id: &str) -> Option<&'static Icon> {
    let id = if id == "anthropic" { "claude-agent" } else { id };
    if matches!(id, "opencode" | "opencode-go") { return Some(&crate::widgets::OPENCODE_LOGO); }
    provider_icons::named(id)
}

/// Infers the downstream model maker's `provider_icons` id from `model_id` (case-insensitive
/// family token match, left-to-right so distilled names like `deepseek-r1-distill-llama-70b` keep
/// their primary maker). Every returned id is a verified key in `provider_icons::named`.
pub fn downstream_maker(model_id: &str) -> Option<&'static str> {
    let lower = model_id.trim_end_matches('/').to_ascii_lowercase();
    let last_seg = lower.bytes().filter(|&b| b == b'/').count();
    let mut prev = "";
    for (seg_idx, seg) in lower.split('/').enumerate() {
        for (tok_idx, tok) in seg.split(|c: char| !c.is_ascii_alphanumeric()).filter(|t| !t.is_empty()).enumerate() {
            let is_o_series =
                matches!(tok, "o1" | "o3" | "o4") && ((seg_idx == last_seg && tok_idx == 0) || prev == "openai");
            if tok.starts_with("gemini") || tok.starts_with("gemma") {
                return Some("google");
            }
            if tok.starts_with("claude") || matches!(tok, "opus" | "sonnet" | "haiku" | "fable" | "mythos") {
                return Some("anthropic");
            }
            if tok.starts_with("gpt") || matches!(tok, "chatgpt" | "codex") || is_o_series {
                return Some("openai");
            }
            if tok.starts_with("deepseek") {
                return Some("deepseek");
            }
            if tok.starts_with("kimi") || matches!(tok, "moonshot" | "moonshotai") {
                return Some("moonshotai");
            }
            if tok == "glm" || tok.strip_prefix("glm").is_some_and(|rest| rest.bytes().all(|b| b.is_ascii_digit())) {
                return Some("zhipuai");
            }
            if tok.starts_with("minimax") {
                return Some("minimax");
            }
            if tok.starts_with("grok") {
                return Some("xai");
            }
            if matches!(tok, "mistral" | "devstral" | "codestral" | "ministral" | "pixtral" | "magistral") {
                return Some("mistral");
            }
            if tok.starts_with("qwen") || tok == "qwq" {
                return Some("alibaba");
            }
            if tok.starts_with("llama") {
                return Some("meta");
            }
            prev = tok;
        }
    }
    None
}

fn is_gateway(id: &str) -> bool {
    id.starts_with("console-")
        || matches!(
            id,
            "opencode"
                | "opencode-go"
                | "openrouter"
                | "vercel"
                | "cloudflare-ai-gateway"
                | "cloudflare-workers-ai"
                | "github-copilot"
                | "github-models"
                | "amazon-bedrock"
                | "azure"
                | "azure-cognitive-services"
                | "google-vertex"
                | "google-vertex-anthropic"
                | "togetherai"
                | "fireworks-ai"
                | "deepinfra"
                | "groq"
                | "baseten"
                | "nebius"
                | "siliconflow"
                | "siliconflow-cn"
                | "chutes"
                | "zenmux"
                | "poe"
                | "helicone"
                | "fastrouter"
                | "requesty"
                | "aihubmix"
                | "302ai"
                | "novita-ai"
                | "huggingface"
                | "ollama-cloud"
        )
}

/// Resolves the provider logo to show for `provider_id`, or `None` when it has none of its own
/// (`packages/app/src/providers/provider-icon.ts` `providerIconID`, `opencode#68460`).
/// Tries an explicit `vendor/` prefix in `model_id` first (`anthropic/claude-opus-4` on a gateway
/// shows Anthropic's), then on gateways the downstream model maker inferred from `model_id`
/// (`gemini-*` on `opencode` shows Google's, `deepseek-*` on `console-*` shows DeepSeek's), then
/// `canonical`, `canonical` without `-token-plan`, `provider_id` without `console-`, and `maker`
/// as a fallback for custom or unbranded providers.
pub fn icon_for(provider_id: &str, canonical: Option<&str>, model_id: Option<&str>) -> Option<&'static Icon> {
    let vendor_lower = model_id
        .and_then(|m| m.split_once('/').map(|(v, _)| v.to_ascii_lowercase()))
        .filter(|v| !is_gateway(v));
    let maker = model_id.and_then(downstream_maker);
    let canonical_base = canonical.and_then(|c| c.strip_suffix("-token-plan"));
    let bare = provider_id.strip_prefix("console-").unwrap_or(provider_id);
    let candidates = if is_gateway(provider_id) {
        [vendor_lower.as_deref(), maker, canonical, canonical_base, Some(bare)]
    } else {
        [vendor_lower.as_deref(), canonical, canonical_base, Some(bare), maker]
    };
    candidates
        .into_iter()
        .flatten()
        // Desktop never draws its `synthetic` mark for a provider (`provider-icon.ts:15`).
        .filter(|id| !id.is_empty() && *id != "synthetic")
        .find_map(|id| {
            if id == "google-ai-plan" {
                Some(&GOOGLE_AI_PLAN)
            } else {
                named(id)
            }
        })
}

pub fn mark(key: &str) -> &'static Icon {
    let id = key.split(':').next().unwrap_or("");
    let bare = id.strip_prefix("console-").unwrap_or(id);
    if id == "google-ai-plan" || bare == "google-ai-plan" {
        return &GOOGLE_AI_PLAN;
    }
    [id, bare, &bare.replace('-', ""), bare.split('-').next().unwrap_or(bare)]
        .into_iter()
        // Desktop never draws its `synthetic` mark for a provider (`provider-group.tsx:33`).
        .filter(|id| *id != "synthetic")
        .find_map(named)
        .unwrap_or(&CUSTOM)
}

/// Desktop's mark for a provider it has no icon for (`providers/custom-managed-provider.svg`,
/// `provider-group.tsx:23-47`), less its backdrop blur.
pub static CUSTOM: Icon = Icon { name: "custom-managed-provider", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6.3 20.3a2.4 2.4 0 0 0 3.4 0L12 18l-6-6-2.3 2.3a2.4 2.4 0 0 0 0 3.4Z" /> <path d="m2 22 3-3" /> <path d="M7.5 13.5 10 11" /> <path d="M10.5 16.5 13 14" /> <path d="m18 3-4 4h6l-4 4" /></g>"# };
