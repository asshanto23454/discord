package main

import (
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"time"
)

// Config represents the payload from frontend
type Config struct {
	BotToken  string   `json:"botToken"`
	GuildID   string   `json:"guildId"`
	Action    string   `json:"action"`
	ChannelIDs []string `json:"channelIds"`
}

func main() {
	http.HandleFunc("/api/action", handleAction)
	http.Handle("/", http.FileServer(http.Dir("./ui")))

	fmt.Println("🚀 Server running on http://localhost:8080")
	log.Fatal(http.ListenAndServe(":8080", nil))
}

func handleAction(w http.ResponseWriter, r *http.Request) {
	if r.Method != "POST" {
		http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
		return
	}

	var config Config
	if err := json.NewDecoder(r.Body).Decode(&config); err != nil {
		http.Error(w, "Invalid JSON", http.StatusBadRequest)
		return
	}

	// Simulated Rate-Limited Discord Action
	// We do NOT implement rapid destruction; we implement safe, slow processing.
	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-cache")
	w.Header().Set("Connection", "keep-alive")

	flusher, ok := w.(http.Flusher)
	if !ok {
		http.Error(w, "Streaming unsupported", http.StatusInternalServerError)
		return
	}

	fmt.Fprintf(w, "data: {\"status\": \"Starting moderation action...\"}\n\n")
	flusher.Flush()

	for _, chID := range config.ChannelIDs {
		// Mock API Request (respecting Discord's rate limits, ~1-2 requests per second)
		time.Sleep(1 * time.Second)
		msg := fmt.Sprintf("Processed channel: %s", chID)
		fmt.Fprintf(w, "data: {\"status\": \"%s\"}\n\n", msg)
		flusher.Flush()
	}

	fmt.Fprintf(w, "data: {\"status\": \"Action completed safely!\"}\n\n")
	flusher.Flush()
}
