//! Row lookup and family costs for a large session catalog.

pub use arcnave_runtime::catalog::*;

pub(crate) static CATALOG: arcnave_kernel::Slot<Catalog> = arcnave_kernel::Slot::new();
