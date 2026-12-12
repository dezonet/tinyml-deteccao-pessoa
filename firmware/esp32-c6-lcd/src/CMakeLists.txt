if(MODELO_INT8)
    set(modelo "../../../pico2h/modelo_int8.c")
else()
    set(modelo "../../../pico2h/modelo_baixa_ram.c")
endif()
idf_component_register(SRCS "main.c" ${modelo}
                       INCLUDE_DIRS "." "../../../pico2h"
                       REQUIRES esp_driver_usb_serial_jtag esp_driver_spi esp_driver_gpio esp_timer)
if(MODELO_INT8)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE MODELO_INT8)
endif()
