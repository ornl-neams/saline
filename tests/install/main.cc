#ifdef SALINE_QUALIFIED_HEADERS
#include <saline/data_store.hh>
#include <saline/default_data_store.hh>
#include <saline/r_kister_data_store.hh>
#include <saline/saline-cpp_export.h>
#include <saline/thermophysical_properties.hh>
#include <saline/utils.hh>
#else
#include <data_store.hh>
#include <default_data_store.hh>
#include <r_kister_data_store.hh>
#include <saline-cpp_export.h>
#include <thermophysical_properties.hh>
#include <utils.hh>
#endif

#ifdef _MSVC_LANG
static_assert(_MSVC_LANG >= 201703L, "Saline must propagate C++17");
#else
static_assert(__cplusplus >= 201703L, "Saline must propagate C++17");
#endif

int main()
{
  saline::Default_Data_Store data;
  saline::R_Kister_Data_Store rk_data;
  saline::Thermophysical_Properties properties;
  return data.size() != 0 || rk_data.size() != 0 ||
         saline::utils::c2k(0.0) != 273.15;
}
