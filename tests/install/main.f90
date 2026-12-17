program installed_consumer
  use default_data_store_M
  use r_kister_data_store_M
  use thermophysical_properties_M
  implicit none
  type(Default_Data_Store) :: data
  type(R_Kister_Data_Store) :: rk_data
  type(Thermophysical_Properties) :: properties

  call data%initialize()
  call rk_data%initialize()
  call properties%initialize()
  call properties%destroy()
  call rk_data%destroy()
  call data%destroy()
end program installed_consumer
