/**
 * @file sv_mock_server.c
 * @brief Standalone Offline Mock JSON-RPC Server
 *
 * Implements a lightweight HTTP/JSON-RPC 2.0 daemon on port 28765 backed by
 * the in-memory Mock engine (libsv_mock.a).
 * Provides an identical communication endpoint as the live in-process adapter.
 */

#include "../include/sv_sdk.h"
#include "../include/sv_mock.h"
#include "../include/sv_rpc_dispatcher.h"
#include <winsock2.h>
#include <ws2tcpip.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define BUFFER_SIZE 65536
#define HTTP_SEND_BUF (BUFFER_SIZE * 2)

static bool g_running = true;

static BOOL WINAPI ConsoleCtrlHandler(DWORD dwCtrlType) {
    if (dwCtrlType == CTRL_C_EVENT || dwCtrlType == CTRL_BREAK_EVENT || dwCtrlType == CTRL_CLOSE_EVENT) {
        printf("\n[Mock Server] Shutdown signal received. Exiting...\n");
        g_running = false;
        return TRUE;
    }
    return FALSE;
}

static int ReadHttpRequest(SOCKET sock, char* buf, int max_len) {
    int total = 0;
    while (total < max_len - 1) {
        int r = recv(sock, buf + total, max_len - 1 - total, 0);
        if (r <= 0) break;
        total += r;
        buf[total] = '\0';
        char* header_end = strstr(buf, "\r\n\r\n");
        if (header_end) {
            char* cl_hdr = strstr(buf, "Content-Length:");
            if (!cl_hdr) cl_hdr = strstr(buf, "content-length:");
            if (cl_hdr) {
                int content_len = atoi(cl_hdr + 15);
                int body_received = total - (int)(header_end + 4 - buf);
                if (body_received >= content_len) break;
            } else {
                break;
            }
        }
    }
    return total;
}

static void HandleClient(SOCKET client_sock) {
    char recv_buf[BUFFER_SIZE];
    int bytes_received = ReadHttpRequest(client_sock, recv_buf, sizeof(recv_buf));
    if (bytes_received <= 0) {
        closesocket(client_sock);
        return;
    }

    char send_buf[HTTP_SEND_BUF];
    char json_resp[BUFFER_SIZE];

    /* Handle CORS OPTIONS preflight */
    if (strncmp(recv_buf, "OPTIONS ", 8) == 0) {
        snprintf(send_buf, sizeof(send_buf),
                 "HTTP/1.1 204 No Content\r\n"
                 "Access-Control-Allow-Origin: *\r\n"
                 "Access-Control-Allow-Methods: POST, GET, OPTIONS\r\n"
                 "Access-Control-Allow-Headers: Content-Type\r\n"
                 "Connection: close\r\n\r\n");
        send(client_sock, send_buf, (int)strlen(send_buf), 0);
        closesocket(client_sock);
        return;
    }

    /* Handle simple GET /status or GET /health */
    if (strncmp(recv_buf, "GET /status", 11) == 0 || strncmp(recv_buf, "GET /health", 11) == 0) {
        const char* health_json = "{\"status\":\"ok\",\"mock\":true,\"server\":\"sv_mock_server\",\"port\":28765}";
        snprintf(send_buf, sizeof(send_buf),
                 "HTTP/1.1 200 OK\r\n"
                 "Content-Type: application/json\r\n"
                 "Access-Control-Allow-Origin: *\r\n"
                 "Content-Length: %d\r\n"
                 "Connection: close\r\n\r\n%s",
                 (int)strlen(health_json), health_json);
        send(client_sock, send_buf, (int)strlen(send_buf), 0);
        closesocket(client_sock);
        return;
    }

    /* Locate HTTP body after headers (\r\n\r\n) */
    char* body = strstr(recv_buf, "\r\n\r\n");
    if (body) {
        body += 4;
    } else {
        body = recv_buf; /* Fallback if raw JSON sent directly without HTTP headers */
    }

    /* Dispatch request */
    sv_rpc_dispatch(body, json_resp, sizeof(json_resp));

    /* Send HTTP response */
    snprintf(send_buf, sizeof(send_buf),
             "HTTP/1.1 200 OK\r\n"
             "Content-Type: application/json\r\n"
             "Access-Control-Allow-Origin: *\r\n"
             "Content-Length: %d\r\n"
             "Connection: close\r\n\r\n%s",
             (int)strlen(json_resp), json_resp);

    send(client_sock, send_buf, (int)strlen(send_buf), 0);
    closesocket(client_sock);
}

int main(int argc, char* argv[]) {
    int port = SV_DEFAULT_RPC_PORT;
    if (argc >= 2) {
        port = atoi(argv[1]);
        if (port <= 0 || port > 65535) port = SV_DEFAULT_RPC_PORT;
    }

    SetConsoleCtrlHandler(ConsoleCtrlHandler, TRUE);

    WSADATA wsaData;
    int wsa_err = WSAStartup(MAKEWORD(2, 2), &wsaData);
    if (wsa_err != 0) {
        fprintf(stderr, "[ERROR] WSAStartup failed: %d\n", wsa_err);
        return 1;
    }

    /* Initialize in-memory mock project */
    sv_mock_reset();

    SOCKET listen_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (listen_sock == INVALID_SOCKET) {
        fprintf(stderr, "[ERROR] Failed to create socket: %d\n", WSAGetLastError());
        WSACleanup();
        return 1;
    }

    /* Allow address reuse */
    int optval = 1;
    setsockopt(listen_sock, SOL_SOCKET, SO_REUSEADDR, (const char*)&optval, sizeof(optval));

    struct sockaddr_in server_addr;
    memset(&server_addr, 0, sizeof(server_addr));
    server_addr.sin_family = AF_INET;
    server_addr.sin_addr.s_addr = inet_addr("127.0.0.1");
    server_addr.sin_port = htons((u_short)port);

    if (bind(listen_sock, (struct sockaddr*)&server_addr, sizeof(server_addr)) == SOCKET_ERROR) {
        fprintf(stderr, "[ERROR] Failed to bind port %d (Error: %d). Is another server already running?\n",
                port, WSAGetLastError());
        closesocket(listen_sock);
        WSACleanup();
        return 1;
    }

    if (listen(listen_sock, 16) == SOCKET_ERROR) {
        fprintf(stderr, "[ERROR] Listen failed: %d\n", WSAGetLastError());
        closesocket(listen_sock);
        WSACleanup();
        return 1;
    }

    printf("============================================================\n");
    printf("Synthesizer V Studio 2 Standalone Mock JSON-RPC Server\n");
    printf("Listening on: http://127.0.0.1:%d\n", port);
    printf("Endpoint:     POST http://127.0.0.1:%d/rpc\n", port);
    printf("Health Check: GET  http://127.0.0.1:%d/status\n", port);
    printf("Press Ctrl+C to stop.\n");
    printf("============================================================\n");

    /* Non-blocking mode with 500ms timeout for graceful shutdown */
    DWORD timeout_ms = 500;
    setsockopt(listen_sock, SOL_SOCKET, SO_RCVTIMEO, (const char*)&timeout_ms, sizeof(timeout_ms));

    while (g_running) {
        struct sockaddr_in client_addr;
        int client_len = sizeof(client_addr);
        SOCKET client_sock = accept(listen_sock, (struct sockaddr*)&client_addr, &client_len);
        if (client_sock != INVALID_SOCKET) {
            HandleClient(client_sock);
        }
    }

    printf("[Mock Server] Closing listening socket...\n");
    closesocket(listen_sock);
    WSACleanup();
    printf("[Mock Server] Stopped cleanly.\n");
    return 0;
}
