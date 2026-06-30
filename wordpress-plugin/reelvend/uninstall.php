<?php
// Clean up plugin options on uninstall.
if (!defined('WP_UNINSTALL_PLUGIN')) {
    exit;
}
delete_option('reelvend_api_base');
delete_option('reelvend_api_token');
delete_option('reelvend_market');
delete_option('reelvend_languages');
