<?php
/**
 * Reelvend API client: thin wrapper over the Reelvend SaaS endpoints.
 * All generation/billing happens on Reelvend; this only forwards requests.
 */

if (!defined('ABSPATH')) {
    exit;
}

class Reelvend_Client {

    private $base;
    private $token;

    public function __construct($base, $token) {
        $this->base  = untrailingslashit($base ? $base : 'https://api.reelvend.com');
        $this->token = $token;
    }

    /**
     * Call quick_generate. $payload is an associative array.
     * Returns array on success, or WP_Error on failure.
     */
    public function quick_generate($payload) {
        $resp = wp_remote_post(
            $this->base . '/api/v1/integrations/quick_generate',
            array(
                'timeout' => 120,
                'headers' => array(
                    'Authorization' => 'Bearer ' . $this->token,
                    'Content-Type'  => 'application/json',
                ),
                'body'    => wp_json_encode($payload),
            )
        );

        if (is_wp_error($resp)) {
            return $resp;
        }
        $code = wp_remote_retrieve_response_code($resp);
        $body = json_decode(wp_remote_retrieve_body($resp), true);
        if ($code < 200 || $code >= 300) {
            $msg = isset($body['detail']['error']['message'])
                ? $body['detail']['error']['message']
                : ('HTTP ' . $code);
            return new WP_Error('reelvend_api', $msg);
        }
        return $body;
    }
}
