pub mod core;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use rayon::prelude::*;

use crate::core::encoders::{
    encode_code128 as encode_code128_core, encode_code39 as encode_code39_core,
    encode_ean13 as encode_ean13_core, encode_ean8 as encode_ean8_core,
    encode_upca as encode_upca_core,
};
use crate::core::render::{render_ascii, render_png, render_svg};

fn encode_by_kind(kind: &str, code: &str) -> Result<(String, String), &'static str> {
    match kind.to_ascii_lowercase().as_str() {
        "ean13" | "ean" => encode_ean13_core(code),
        "ean8" => encode_ean8_core(code),
        "upca" | "upc" => encode_upca_core(code),
        "code39" => encode_code39_core(code, true),
        "code128" => encode_code128_core(code),
        _ => Err("Unsupported barcode symbology"),
    }
}

#[pyfunction]
fn encode_ean13(code: &str) -> PyResult<(String, String)> {
    encode_ean13_core(code).map_err(PyValueError::new_err)
}

#[pyfunction]
fn encode_ean8(code: &str) -> PyResult<(String, String)> {
    encode_ean8_core(code).map_err(PyValueError::new_err)
}

#[pyfunction]
fn encode_upca(code: &str) -> PyResult<(String, String)> {
    encode_upca_core(code).map_err(PyValueError::new_err)
}

#[pyfunction]
#[pyo3(signature = (code, add_checksum=true))]
fn encode_code39(code: &str, add_checksum: bool) -> PyResult<(String, String)> {
    encode_code39_core(code, add_checksum).map_err(PyValueError::new_err)
}

#[pyfunction]
fn encode_code128(code: &str) -> PyResult<(String, String)> {
    encode_code128_core(code).map_err(PyValueError::new_err)
}

#[pyfunction]
#[allow(clippy::too_many_arguments)]
#[pyo3(signature = (kind, code, module_width=0.33, module_height=15.0, quiet_zone=6.5, write_text=true))]
fn make_svg<'py>(
    py: Python<'py>,
    kind: &str,
    code: &str,
    module_width: f64,
    module_height: f64,
    quiet_zone: f64,
    write_text: bool,
) -> PyResult<Bound<'py, PyBytes>> {
    let svg = py
        .allow_threads(|| {
            let (full, bits) = encode_by_kind(kind, code)?;
            let label = if write_text {
                Some(full.as_str())
            } else {
                None
            };
            Ok::<Vec<u8>, &'static str>(render_svg(
                &bits,
                module_width,
                module_height,
                quiet_zone,
                label,
            ))
        })
        .map_err(PyValueError::new_err)?;
    Ok(PyBytes::new(py, &svg))
}

#[pyfunction]
#[pyo3(signature = (kind, code, module_width=2, height_px=120, quiet_zone_mods=10))]
fn make_png<'py>(
    py: Python<'py>,
    kind: &str,
    code: &str,
    module_width: usize,
    height_px: usize,
    quiet_zone_mods: usize,
) -> PyResult<Bound<'py, PyBytes>> {
    let png = py
        .allow_threads(|| {
            let (_, bits) = encode_by_kind(kind, code)?;
            Ok::<Vec<u8>, &'static str>(render_png(&bits, module_width, height_px, quiet_zone_mods))
        })
        .map_err(PyValueError::new_err)?;
    Ok(PyBytes::new(py, &png))
}

#[pyfunction]
fn make_ascii(py: Python<'_>, kind: &str, code: &str) -> PyResult<String> {
    py.allow_threads(|| {
        let (_, bits) = encode_by_kind(kind, code)?;
        Ok::<String, &'static str>(render_ascii(&bits))
    })
    .map_err(PyValueError::new_err)
}

#[pyfunction]
#[pyo3(signature = (kind, items, module_width=2, height_px=120, quiet_zone_mods=10))]
fn make_batch_png<'py>(
    py: Python<'py>,
    kind: &str,
    items: Vec<String>,
    module_width: usize,
    height_px: usize,
    quiet_zone_mods: usize,
) -> PyResult<Vec<Bound<'py, PyBytes>>> {
    let results = py
        .allow_threads(|| {
            items
                .par_iter()
                .map(|code| {
                    let (_, bits) = encode_by_kind(kind, code)?;
                    Ok::<Vec<u8>, &'static str>(render_png(
                        &bits,
                        module_width,
                        height_px,
                        quiet_zone_mods,
                    ))
                })
                .collect::<Result<Vec<Vec<u8>>, &'static str>>()
        })
        .map_err(PyValueError::new_err)?;
    Ok(results.into_iter().map(|b| PyBytes::new(py, &b)).collect())
}

#[pyfunction]
#[allow(clippy::too_many_arguments)]
#[pyo3(signature = (kind, items, module_width=0.33, module_height=15.0, quiet_zone=6.5, write_text=true))]
fn make_batch_svg<'py>(
    py: Python<'py>,
    kind: &str,
    items: Vec<String>,
    module_width: f64,
    module_height: f64,
    quiet_zone: f64,
    write_text: bool,
) -> PyResult<Vec<Bound<'py, PyBytes>>> {
    let results = py
        .allow_threads(|| {
            items
                .par_iter()
                .map(|code| {
                    let (full, bits) = encode_by_kind(kind, code)?;
                    let label = if write_text {
                        Some(full.as_str())
                    } else {
                        None
                    };
                    Ok::<Vec<u8>, &'static str>(render_svg(
                        &bits,
                        module_width,
                        module_height,
                        quiet_zone,
                        label,
                    ))
                })
                .collect::<Result<Vec<Vec<u8>>, &'static str>>()
        })
        .map_err(PyValueError::new_err)?;
    Ok(results.into_iter().map(|b| PyBytes::new(py, &b)).collect())
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(encode_ean13, m)?)?;
    m.add_function(wrap_pyfunction!(encode_ean8, m)?)?;
    m.add_function(wrap_pyfunction!(encode_upca, m)?)?;
    m.add_function(wrap_pyfunction!(encode_code39, m)?)?;
    m.add_function(wrap_pyfunction!(encode_code128, m)?)?;
    m.add_function(wrap_pyfunction!(make_svg, m)?)?;
    m.add_function(wrap_pyfunction!(make_png, m)?)?;
    m.add_function(wrap_pyfunction!(make_ascii, m)?)?;
    m.add_function(wrap_pyfunction!(make_batch_png, m)?)?;
    m.add_function(wrap_pyfunction!(make_batch_svg, m)?)?;
    Ok(())
}
