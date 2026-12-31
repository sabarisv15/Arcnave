//! Thin adapter binding `arcnave_runtime::machines::fork` to [`crate::rewind::SavedDraft`].

use crate::rewind::SavedDraft;

pub use arcnave_runtime::machines::fork::{Surface, TIMEOUT_SECS, Target};

pub type Boundary = arcnave_runtime::machines::fork::Boundary<SavedDraft>;
pub type State = arcnave_runtime::machines::fork::State<SavedDraft>;
pub type Fork = arcnave_runtime::machines::fork::Fork<SavedDraft>;
pub type Event = arcnave_runtime::machines::fork::Event<SavedDraft>;
pub type Effect = arcnave_runtime::machines::fork::Effect<SavedDraft>;
