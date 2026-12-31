//! Thin adapter binding `arcnave_runtime::machines::rewind` to [`SavedDraft`].

use super::SavedDraft;

pub use arcnave_runtime::machines::rewind::{DOUBT_SECS, TIMEOUT_SECS};

pub type Rollback = arcnave_runtime::machines::rewind::Rollback<SavedDraft>;
pub type Operation = arcnave_runtime::machines::rewind::Operation<SavedDraft>;
pub type Doubt = arcnave_runtime::machines::rewind::Doubt<SavedDraft>;
pub type State = arcnave_runtime::machines::rewind::State<SavedDraft>;
pub type SessionRevert = arcnave_runtime::machines::rewind::SessionRevert<SavedDraft>;
pub type Event = arcnave_runtime::machines::rewind::Event<SavedDraft>;
pub type Effect = arcnave_runtime::machines::rewind::Effect<SavedDraft>;
