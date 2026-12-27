# Included at the end of the generated CMakeLists.txt by run-live.sh.
get_target_property(_live_sources transfers_transfer_worker SOURCES)
list(REMOVE_ITEM _live_sources cmd/service/main.cpp)
add_executable(live_transfers live/live_transfers.cpp ${_live_sources})
target_compile_features(live_transfers PRIVATE cxx_std_20)
get_target_property(_live_includes transfers_transfer_worker INCLUDE_DIRECTORIES)
target_include_directories(live_transfers PRIVATE ${_live_includes})
get_target_property(_live_libraries transfers_transfer_worker LINK_LIBRARIES)
target_link_libraries(live_transfers PRIVATE ${_live_libraries})
