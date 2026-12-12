idf_component_register(SRCS "main.c" "../../../pico2h/modelo_baixa_ram.c"
                       INCLUDE_DIRS "." "../../../pico2h"
                       REQUIRES esp_driver_usb_serial_jtag esp_driver_spi esp_driver_gpio esp_timer)
