package freshstate

import (
	"testing"
	"time"
)

func TestCacheSetAndGet(t *testing.T) {
	cache := NewCache()
	cache.Set("session:1", "active")

	got, ok := cache.Get("session:1")
	if !ok || got != "active" {
		t.Fatalf("expected active session before invalidation, got %q (ok=%v)", got, ok)
	}
}

func TestCacheInvalidateAsync(t *testing.T) {
	cache := NewCache()
	cache.Set("session:1", "active")

	before, ok := cache.Get("session:1")
	if !ok || before != "active" {
		t.Fatalf("expected active entry before invalidation, got %q (ok=%v)", before, ok)
	}

	cache.InvalidateAsync("session:1")
	time.Sleep(50 * time.Millisecond)

	if got, exists := cache.Get("session:1"); exists {
		t.Fatalf("expected key to be evicted after invalidation, still got %q", got)
	}
}
