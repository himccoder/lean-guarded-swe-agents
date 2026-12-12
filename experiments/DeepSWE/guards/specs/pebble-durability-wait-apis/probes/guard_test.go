package guard

// All probes of the spec in one test binary (built by setup.sh against /app).
// Conventions: GUARD_VIOLATION lines are what the probe observed that the task text forbids;
// GUARD_NOINFO lines mean the scenario could not be built (probe exits 2).
// Only the public API is used. Sequence numbers are values of the (internal) SeqNum type obtained from
// the API (Batch.SeqNum, BatchDurableInfo.SeqNum, DurableState); the type is never named.

import (
	"context"
	"errors"
	"fmt"
	"reflect"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/cockroachdb/pebble"
	"github.com/cockroachdb/pebble/vfs"
	"github.com/cockroachdb/pebble/vfs/errorfs"
)

// ---------------------------------------------------------------- helpers

func viol(t *testing.T, format string, args ...any) {
	t.Helper()
	fmt.Printf("GUARD_VIOLATION: "+format+"\n", args...)
	t.Fail()
}

func noinfo(t *testing.T, format string, args ...any) {
	t.Helper()
	fmt.Printf("GUARD_NOINFO: "+format+"\n", args...)
	t.FailNow()
}

type quietLogger struct{ fatals atomic.Int32 }

func (l *quietLogger) Infof(string, ...interface{})  {}
func (l *quietLogger) Errorf(string, ...interface{}) {}
func (l *quietLogger) Fatalf(string, ...interface{}) { l.fatals.Add(1) }

type recorder struct {
	mu    sync.Mutex
	infos []pebble.BatchDurableInfo
}

func (r *recorder) cb(i pebble.BatchDurableInfo) {
	r.mu.Lock()
	r.infos = append(r.infos, i)
	r.mu.Unlock()
}
func (r *recorder) count() int {
	r.mu.Lock()
	defer r.mu.Unlock()
	return len(r.infos)
}
func (r *recorder) all() []pebble.BatchDurableInfo {
	r.mu.Lock()
	defer r.mu.Unlock()
	return append([]pebble.BatchDurableInfo(nil), r.infos...)
}

type cfg struct {
	fs         vfs.FS
	dir        string
	disableWAL bool
	memSize    uint64
	rec        *recorder
}

func open(t *testing.T, c cfg) *pebble.DB {
	t.Helper()
	if c.fs == nil {
		c.fs = vfs.NewMem()
	}
	if c.dir == "" {
		c.dir = "db"
	}
	o := &pebble.Options{FS: c.fs, Logger: &quietLogger{}, DisableWAL: c.disableWAL, MemTableSize: c.memSize}
	if c.rec != nil {
		o.EventListener = &pebble.EventListener{BatchDurable: c.rec.cb}
	}
	db, err := pebble.Open(c.dir, o)
	if err != nil {
		noinfo(t, "pebble.Open failed: %v", err)
	}
	return db
}

func sl[T any](v ...T) []T { return v }

// eventually polls cond until true or d elapses.
func eventually(d time.Duration, cond func() bool) bool {
	end := time.Now().Add(d)
	for {
		if cond() {
			return true
		}
		if time.Now().After(end) {
			return false
		}
		time.Sleep(5 * time.Millisecond)
	}
}

// commit performs one single-key commit with the given options and returns the committed batch
// (its SeqNum() is the sequence number of that single key).
func commit(t *testing.T, db *pebble.DB, key string, opts *pebble.WriteOptions) *pebble.Batch {
	t.Helper()
	b := db.NewBatch()
	if err := b.Set([]byte(key), []byte("value-"+key), nil); err != nil {
		noinfo(t, "batch.Set failed: %v", err)
	}
	if err := db.Apply(b, opts); err != nil {
		noinfo(t, "db.Apply failed: %v", err)
	}
	return b
}

var syncOpts = &pebble.WriteOptions{Sync: true}
var noSyncOpts = &pebble.WriteOptions{Sync: false}

func goWait(f func() error) <-chan error {
	ch := make(chan error, 1)
	go func() { ch <- f() }()
	return ch
}

func recvErr(ch <-chan error, d time.Duration) (error, bool) {
	select {
	case e := <-ch:
		return e, true
	case <-time.After(d):
		return nil, false
	}
}

func notDone(ch <-chan error, d time.Duration) bool {
	select {
	case <-ch:
		return false
	case <-time.After(d):
		return true
	}
}

// ---------------------------------------------------------------- R0: smoke

func TestR0(t *testing.T) {
	r := &recorder{}
	db := open(t, cfg{rec: r})
	defer db.Close()
	b := commit(t, db, "k", &pebble.WriteOptions{Sync: true, CommitCorrelationID: 42})
	if !eventually(10*time.Second, func() bool { return r.count() >= 1 }) {
		viol(t, "EventListener.BatchDurable was not called within 10s after a Sync commit (db.Apply with WriteOptions{Sync: true})")
		return
	}
	info := r.all()[0]
	seq := b.SeqNum()
	ctx := context.Background()
	if err := db.WaitForDurability(seq); err != nil {
		viol(t, "WaitForDurability(%v) after a Sync commit returned %v, expected nil", seq, err)
	}
	if err := db.WaitForDurabilityContext(ctx, seq); err != nil {
		viol(t, "WaitForDurabilityContext(%v) returned %v, expected nil", seq, err)
	}
	if err := db.WaitForDurabilityBatch(sl(seq)); err != nil {
		viol(t, "WaitForDurabilityBatch([%v]) returned %v, expected nil", seq, err)
	}
	if err := db.WaitForDurabilityBatchContext(ctx, sl(seq)); err != nil {
		viol(t, "WaitForDurabilityBatchContext([%v]) returned %v, expected nil", seq, err)
	}
	if err := db.WaitForJobDurability(info.JobID); err != nil {
		viol(t, "WaitForJobDurability(%d) for a job ID delivered to BatchDurable returned %v, expected nil", info.JobID, err)
	}
	if err := db.WaitForJobDurabilityContext(ctx, info.JobID); err != nil {
		viol(t, "WaitForJobDurabilityContext(%d) returned %v, expected nil", info.JobID, err)
	}
	if _, err := db.DurableState(); err != nil {
		viol(t, "DurableState() returned error %v after a successful Sync commit", err)
	}
	ch := db.DurabilityNotify(seq)
	if e, ok := recvErr(ch, 10*time.Second); !ok || e != nil {
		viol(t, "DurabilityNotify(%v) for an already durable seqnum: received nil=%v err=%v within 10s, expected a nil error", seq, !ok, e)
	}
	if !eventually(10*time.Second, func() bool { return db.DurabilityStats().TotalDurableCommits >= 1 }) {
		viol(t, "DurabilityStats().TotalDurableCommits = %d 10s after one Sync commit, expected >= 1", db.DurabilityStats().TotalDurableCommits)
	}
	_ = db.Metrics().DurableCommitCount
	_ = db.Metrics().DurableCommitDuration
}

// ---------------------------------------------------------------- R1: exactly once per Sync commit

func TestR1(t *testing.T) {
	r := &recorder{}
	db := open(t, cfg{rec: r, memSize: 1 << 20})
	defer db.Close()
	expected := 0
	check := func(name string, do func() error) {
		t.Helper()
		before := r.count()
		if err := do(); err != nil {
			noinfo(t, "%s: write failed: %v", name, err)
		}
		expected++
		if !eventually(10*time.Second, func() bool { return r.count() >= before+1 }) {
			viol(t, "%s: BatchDurable was not called within 10s after this Sync commit (calls so far %d, expected %d)", name, r.count(), expected)
			return
		}
		time.Sleep(60 * time.Millisecond)
		if got := r.count(); got != before+1 {
			viol(t, "%s: BatchDurable called %d times for this single Sync commit, expected exactly 1", name, got-before)
		}
	}
	k := func(s string) []byte { return []byte(s) }
	check("db.Set(Sync:true)", func() error { return db.Set(k("a"), k("1"), syncOpts) })
	check("db.Set(nil opts: default is Sync)", func() error { return db.Set(k("b"), k("1"), nil) })
	check("pebble.Sync", func() error { return db.Set(k("c"), k("1"), pebble.Sync) })
	check("db.Delete", func() error { return db.Delete(k("a"), syncOpts) })
	check("db.Merge", func() error { return db.Merge(k("m"), k("x"), syncOpts) })
	check("db.DeleteRange", func() error { return db.DeleteRange(k("x"), k("y"), syncOpts) })
	check("db.Apply(multi-key batch)", func() error {
		b := db.NewBatch()
		for i := 0; i < 10; i++ {
			_ = b.Set(k(fmt.Sprintf("multi%d", i)), k("v"), nil)
		}
		return db.Apply(b, syncOpts)
	})
	check("Batch.Commit(Sync)", func() error {
		b := db.NewBatch()
		_ = b.Set(k("bc"), k("v"), nil)
		return b.Commit(syncOpts)
	})
	check("db.Apply(large batch, goes through the flushable-batch path)", func() error {
		b := db.NewBatch()
		_ = b.Set(k("large"), make([]byte, 700<<10), nil)
		return db.Apply(b, syncOpts)
	})
	check("db.ApplyNoSyncWait + Batch.SyncWait", func() error {
		b := db.NewBatch()
		_ = b.Set(k("nsw"), k("v"), nil)
		if err := db.ApplyNoSyncWait(b, syncOpts); err != nil {
			return err
		}
		return b.SyncWait()
	})
	// Concurrent commits (group commit): one callback per batch, each with its own job ID and seqnum.
	before := r.count()
	const G, N = 8, 10
	var wg sync.WaitGroup
	for g := 0; g < G; g++ {
		wg.Add(1)
		go func(g int) {
			defer wg.Done()
			for i := 0; i < N; i++ {
				_ = db.Set([]byte(fmt.Sprintf("conc-%d-%d", g, i)), []byte("v"), syncOpts)
			}
		}(g)
	}
	wg.Wait()
	if !eventually(10*time.Second, func() bool { return r.count() >= before+G*N }) {
		viol(t, "%d concurrent Sync commits produced %d BatchDurable calls within 10s, expected exactly %d (one per commit)", G*N, r.count()-before, G*N)
		return
	}
	time.Sleep(100 * time.Millisecond)
	if got := r.count() - before; got != G*N {
		viol(t, "%d concurrent Sync commits produced %d BatchDurable calls, expected exactly %d (one per commit)", G*N, got, G*N)
	}
	jobs := map[int]bool{}
	for _, in := range r.all()[before:] {
		if jobs[in.JobID] {
			viol(t, "two BatchDurable calls carried the same JobID %d; each Sync commit should have its own", in.JobID)
			break
		}
		jobs[in.JobID] = true
	}
	// data written is readable (existing behaviour preserved)
	if v, c, err := db.Get([]byte("conc-3-4")); err != nil || string(v) != "v" {
		viol(t, "db.Get(conc-3-4) = %q, %v after Sync commit with BatchDurable configured; expected \"v\"", v, err)
	} else {
		c.Close()
	}
}

// ---------------------------------------------------------------- R2: non-sync and DisableWAL never trigger

func TestR2(t *testing.T) {
	r := &recorder{}
	db := open(t, cfg{rec: r, memSize: 1 << 20})
	k := func(s string) []byte { return []byte(s) }
	_ = db.Set(k("a"), k("1"), noSyncOpts)
	_ = db.Set(k("b"), k("1"), pebble.NoSync)
	_ = db.Delete(k("a"), noSyncOpts)
	b := db.NewBatch()
	_ = b.Set(k("c"), k("1"), nil)
	_ = b.Set(k("d"), k("1"), nil)
	_ = db.Apply(b, noSyncOpts)
	b2 := db.NewBatch()
	_ = b2.Set(k("e"), k("1"), nil)
	_ = b2.Commit(noSyncOpts)
	b3 := db.NewBatch()
	_ = b3.Set(k("large"), make([]byte, 700<<10), nil)
	_ = db.Apply(b3, noSyncOpts)
	time.Sleep(300 * time.Millisecond)
	if n := r.count(); n != 0 {
		viol(t, "BatchDurable called %d times after only non-sync writes (WriteOptions{Sync:false}); expected 0 (first: %+v)", n, r.all()[0])
	}
	// the DB must still work: a sync write fires exactly once afterwards
	if err := db.Set(k("s"), k("1"), syncOpts); err != nil {
		noinfo(t, "sync write failed: %v", err)
	}
	if !eventually(10*time.Second, func() bool { return r.count() >= 1 }) {
		viol(t, "no BatchDurable call for a Sync commit that followed non-sync writes")
	}
	db.Close()

	// DisableWAL
	r2 := &recorder{}
	db2 := open(t, cfg{rec: r2, disableWAL: true, dir: "db2"})
	defer db2.Close()
	_ = db2.Set(k("a"), k("1"), noSyncOpts)
	_ = db2.Set(k("b"), k("1"), syncOpts) // may be rejected by the existing "WAL disabled" check
	b4 := db2.NewBatch()
	_ = b4.Set(k("c"), k("1"), nil)
	_ = db2.Apply(b4, noSyncOpts)
	_ = db2.Flush()
	time.Sleep(300 * time.Millisecond)
	if n := r2.count(); n != 0 {
		viol(t, "BatchDurable called %d times on a DB with DisableWAL=true; expected 0 (first: %+v)", n, r2.all()[0])
	}
}

// ---------------------------------------------------------------- R3: BatchDurableInfo fields

func TestR3(t *testing.T) {
	r := &recorder{}
	// real file system so that measured durations are real
	db := open(t, cfg{rec: r, fs: vfs.Default, dir: t.TempDir()})
	defer db.Close()
	// (a) a 3-key batch with a correlation ID
	b := db.NewBatch()
	_ = b.Set([]byte("key-aaaa"), []byte("value-aaaaaaaa"), nil)
	_ = b.Set([]byte("key-bbbb"), []byte("value-bbbbbbbb"), nil)
	_ = b.Delete([]byte("key-cccc"), nil)
	const corr = uint64(0xABCDEF0123)
	if err := db.Apply(b, &pebble.WriteOptions{Sync: true, CommitCorrelationID: corr}); err != nil {
		noinfo(t, "Apply failed: %v", err)
	}
	if !eventually(10*time.Second, func() bool { return r.count() >= 1 }) {
		viol(t, "BatchDurable not called within 10s after a Sync commit")
		return
	}
	in := r.all()[0]
	if in.CorrelationID != corr {
		viol(t, "BatchDurableInfo.CorrelationID = %#x, expected %#x (WriteOptions.CommitCorrelationID of the commit)", in.CorrelationID, corr)
	}
	if in.KeyCount != 3 {
		viol(t, "BatchDurableInfo.KeyCount = %d for a batch with 2 Sets and 1 Delete, expected 3", in.KeyCount)
	}
	if in.BatchSize < len("key-aaaa")+len("value-aaaaaaaa")+len("key-bbbb")+len("value-bbbbbbbb")+len("key-cccc") {
		viol(t, "BatchDurableInfo.BatchSize = %d, smaller than the keys and values it encodes (at least 52 bytes expected)", in.BatchSize)
	}
	if in.Err != nil {
		viol(t, "BatchDurableInfo.Err = %v for a successful Sync commit, expected nil", in.Err)
	}
	if in.ApplyDuration <= 0 {
		viol(t, "BatchDurableInfo.ApplyDuration = %v for a successful Sync commit, expected > 0", in.ApplyDuration)
	}
	if in.SyncDuration <= 0 {
		viol(t, "BatchDurableInfo.SyncDuration = %v for a successful Sync commit, expected > 0", in.SyncDuration)
	}
	// (b) single-key batches: SeqNum equals the batch's sequence number; correlation ID is per commit
	b1 := commit(t, db, "single-1", &pebble.WriteOptions{Sync: true, CommitCorrelationID: 7})
	b2 := commit(t, db, "single-2", syncOpts)
	if !eventually(10*time.Second, func() bool { return r.count() >= 3 }) {
		viol(t, "BatchDurable not called for the following Sync commits")
		return
	}
	all := r.all()
	if all[1].SeqNum != b1.SeqNum() || all[2].SeqNum != b2.SeqNum() {
		viol(t, "BatchDurableInfo.SeqNum = %v, %v for two single-key commits whose batch sequence numbers are %v, %v", all[1].SeqNum, all[2].SeqNum, b1.SeqNum(), b2.SeqNum())
	}
	if all[1].CorrelationID != 7 {
		viol(t, "BatchDurableInfo.CorrelationID = %d, expected 7", all[1].CorrelationID)
	}
	if all[2].CorrelationID != 0 {
		viol(t, "BatchDurableInfo.CorrelationID = %d for a commit without CommitCorrelationID, expected 0", all[2].CorrelationID)
	}
	if all[1].KeyCount != 1 || all[2].KeyCount != 1 {
		viol(t, "BatchDurableInfo.KeyCount = %d, %d for single-key batches, expected 1, 1", all[1].KeyCount, all[2].KeyCount)
	}
}

// ---------------------------------------------------------------- R5: failures

type failFS struct {
	vfs.FS
	on atomic.Bool
}

func TestR5(t *testing.T) {
	r := &recorder{}
	var armed atomic.Bool
	inj := errorfs.InjectorFunc(func(op errorfs.Op) error {
		if !armed.Load() {
			return nil
		}
		switch op.Kind {
		case errorfs.OpFileSync, errorfs.OpFileSyncData, errorfs.OpFileSyncTo:
			if strings.HasSuffix(op.Path, ".log") {
				return errorfs.ErrInjected
			}
		}
		return nil
	})
	efs := errorfs.Wrap(vfs.NewMem(), inj)
	db := open(t, cfg{rec: r, fs: efs})
	ok := commit(t, db, "ok", syncOpts)
	if !eventually(10*time.Second, func() bool { return r.count() >= 1 }) {
		noinfo(t, "no BatchDurable call for the successful commit before injecting the failure")
	}
	if r.all()[0].Err != nil {
		noinfo(t, "unexpected error before injection: %v", r.all()[0].Err)
	}
	if st, err := db.DurableState(); err != nil {
		viol(t, "DurableState() = (%v, %v) before any failure, expected a nil error", st, err)
	}
	_ = ok

	armed.Store(true)
	done := make(chan *pebble.Batch, 1)
	go func() {
		b := db.NewBatch()
		_ = b.Set([]byte("doomed"), []byte("v"), nil)
		_ = db.Apply(b, syncOpts) // the commit's own error handling (Logger.Fatalf) is not what is tested
		done <- b
	}()
	var failed *pebble.Batch
	select {
	case failed = <-done:
	case <-time.After(30 * time.Second):
		noinfo(t, "commit with failing WAL sync did not return within 30s")
	}
	armed.Store(false)
	if !eventually(10*time.Second, func() bool { return r.count() >= 2 }) {
		viol(t, "BatchDurable was not called for a Sync commit whose WAL sync failed (it must fire even on failure); calls=%d", r.count())
		return
	}
	time.Sleep(100 * time.Millisecond)
	if n := r.count(); n != 2 {
		viol(t, "BatchDurable called %d times in total for one good and one failed Sync commit, expected 2", n)
	}
	in := r.all()[1]
	if in.Err == nil {
		viol(t, "BatchDurableInfo.Err = nil for a Sync commit whose WAL sync failed, expected non-nil")
	}
	fseq := failed.SeqNum()
	if in.SeqNum != fseq {
		viol(t, "BatchDurableInfo.SeqNum = %v for the failed single-key commit with batch sequence number %v", in.SeqNum, fseq)
	}
	// every observer must see the failure
	if _, err := db.DurableState(); err == nil {
		viol(t, "DurableState() returned a nil error after a WAL sync failure; expected the first latched error")
	}
	st := db.DurabilityStats()
	if st.FirstErr == nil {
		viol(t, "DurabilityStats().FirstErr = nil after a WAL sync failure, expected non-nil")
	}
	if st.TotalFailedCommits != 1 {
		viol(t, "DurabilityStats().TotalFailedCommits = %d after one failed Sync commit, expected 1", st.TotalFailedCommits)
	}
	if st.TotalDurableCommits != 1 {
		viol(t, "DurabilityStats().TotalDurableCommits = %d after one good and one failed Sync commit, expected 1", st.TotalDurableCommits)
	}
	ctx := context.Background()
	if err := db.WaitForDurability(fseq); err == nil {
		viol(t, "WaitForDurability(%v) of the seqnum whose WAL sync failed returned nil, expected an error", fseq)
	}
	if err := db.WaitForDurabilityContext(ctx, fseq); err == nil {
		viol(t, "WaitForDurabilityContext(%v) of the seqnum whose WAL sync failed returned nil, expected an error", fseq)
	}
	if err := db.WaitForDurabilityBatch(sl(fseq)); err == nil {
		viol(t, "WaitForDurabilityBatch([%v]) of the seqnum whose WAL sync failed returned nil, expected an error", fseq)
	}
	if e, ok := recvErr(db.DurabilityNotify(fseq), 10*time.Second); !ok || e == nil {
		viol(t, "DurabilityNotify(%v) of the seqnum whose WAL sync failed delivered (%v, received=%v), expected a non-nil error", fseq, e, ok)
	}
	// durability errors take precedence over context cancellation
	cctx, cancel := context.WithCancel(context.Background())
	cancel()
	if err := db.WaitForDurabilityContext(cctx, fseq); err == nil || errors.Is(err, context.Canceled) {
		viol(t, "WaitForDurabilityContext(already-cancelled ctx, %v) after a WAL sync failure returned %v; expected the durability error, not the context error", fseq, err)
	}
	if err := db.WaitForDurabilityBatchContext(cctx, sl(fseq)); err == nil || errors.Is(err, context.Canceled) {
		viol(t, "WaitForDurabilityBatchContext(already-cancelled ctx, [%v]) after a WAL sync failure returned %v; expected the durability error, not the context error", fseq, err)
	}
	go db.Close() // may fail or block after an injected WAL failure; not part of this probe
}

// ---------------------------------------------------------------- R6: WaitForDurability / Batch variants

func TestR6(t *testing.T) {
	db := open(t, cfg{}) // no BatchDurable configured
	defer db.Close()
	ctx := context.Background()
	// nil/empty slices succeed even before any commit
	if err := db.WaitForDurabilityBatch(nil); err != nil {
		viol(t, "WaitForDurabilityBatch(nil) returned %v, expected nil", err)
	}
	b0 := commit(t, db, "k0", syncOpts)
	s0 := b0.SeqNum()
	if err := db.WaitForDurabilityBatch(sl(s0)[:0]); err != nil {
		viol(t, "WaitForDurabilityBatch(empty slice) returned %v, expected nil", err)
	}
	if err := db.WaitForDurabilityBatchContext(ctx, nil); err != nil {
		viol(t, "WaitForDurabilityBatchContext(nil) returned %v, expected nil", err)
	}
	if err := db.WaitForDurability(0); err != nil {
		viol(t, "WaitForDurability(0) after a commit returned %v, expected nil", err)
	}
	if err := db.WaitForDurabilityContext(ctx, 0); err != nil {
		viol(t, "WaitForDurabilityContext(0) after a commit returned %v, expected nil", err)
	}
	// already-durable seqnums
	b1 := commit(t, db, "k1", syncOpts)
	s1 := b1.SeqNum()
	for name, f := range map[string]func() error{
		"WaitForDurability":             func() error { return db.WaitForDurability(s1) },
		"WaitForDurabilityContext":      func() error { return db.WaitForDurabilityContext(ctx, s1) },
		"WaitForDurabilityBatch":        func() error { return db.WaitForDurabilityBatch(sl(s0, s1)) },
		"WaitForDurabilityBatchContext": func() error { return db.WaitForDurabilityBatchContext(ctx, sl(s0, s1)) },
	} {
		ch := goWait(f)
		if e, ok := recvErr(ch, 10*time.Second); !ok || e != nil {
			viol(t, "%s on already durable seqnum(s) %v,%v returned (%v, returned=%v), expected nil promptly", name, s0, s1, e, ok)
		}
	}
	// blocking until the seqnum is durable
	target := s1 + 6
	single := goWait(func() error { return db.WaitForDurability(target) })
	singleCtx := goWait(func() error { return db.WaitForDurabilityContext(ctx, target) })
	batch := goWait(func() error { return db.WaitForDurabilityBatch(sl(s1, target)) })
	batchCtx := goWait(func() error { return db.WaitForDurabilityBatchContext(ctx, sl(s1, target)) })
	time.Sleep(300 * time.Millisecond)
	if hs, _ := db.DurableState(); hs >= target {
		noinfo(t, "target seqnum already durable (%v >= %v)", hs, target)
	}
	for name, ch := range map[string]<-chan error{"WaitForDurability": single, "WaitForDurabilityContext": singleCtx, "WaitForDurabilityBatch": batch, "WaitForDurabilityBatchContext": batchCtx} {
		select {
		case e := <-ch:
			viol(t, "%s(%v) returned (%v) before that sequence number was durable (highest committed is %v); it must block", name, target, e, s1)
		default:
		}
	}
	for i := 0; i < 12; i++ {
		commit(t, db, fmt.Sprintf("more-%d", i), syncOpts)
	}
	for name, ch := range map[string]<-chan error{"WaitForDurability": single, "WaitForDurabilityContext": singleCtx, "WaitForDurabilityBatch": batch, "WaitForDurabilityBatchContext": batchCtx} {
		if e, ok := recvErr(ch, 15*time.Second); !ok {
			viol(t, "%s(%v) still blocked 15s after 12 further Sync commits made that sequence number durable", name, target)
		} else if e != nil {
			viol(t, "%s(%v) returned %v after the sequence number became durable, expected nil", name, target, e)
		}
	}
	// context cancellation / deadline
	far := s1 + 1000000
	cctx, cancel := context.WithCancel(context.Background())
	wc := goWait(func() error { return db.WaitForDurabilityContext(cctx, far) })
	wb := goWait(func() error { return db.WaitForDurabilityBatchContext(cctx, sl(far)) })
	time.Sleep(200 * time.Millisecond)
	cancel()
	for name, ch := range map[string]<-chan error{"WaitForDurabilityContext": wc, "WaitForDurabilityBatchContext": wb} {
		e, ok := recvErr(ch, 10*time.Second)
		if !ok {
			viol(t, "%s did not return within 10s after its context was cancelled", name)
		} else if e == nil || !errors.Is(e, context.Canceled) {
			viol(t, "%s after context cancellation returned %v, expected the context error (context.Canceled)", name, e)
		}
	}
	dctx, cancel2 := context.WithTimeout(context.Background(), 150*time.Millisecond)
	defer cancel2()
	if e, ok := recvErr(goWait(func() error { return db.WaitForDurabilityContext(dctx, far) }), 10*time.Second); !ok || e == nil || !errors.Is(e, context.DeadlineExceeded) {
		viol(t, "WaitForDurabilityContext with a 150ms deadline on an unreachable seqnum returned (%v, returned=%v), expected context.DeadlineExceeded", e, ok)
	}
}

// ---------------------------------------------------------------- R8: job durability

func TestR8(t *testing.T) {
	r := &recorder{}
	db := open(t, cfg{rec: r})
	defer db.Close()
	ctx := context.Background()
	for i := 0; i < 5; i++ {
		commit(t, db, fmt.Sprintf("k%d", i), syncOpts)
	}
	if !eventually(10*time.Second, func() bool { return r.count() >= 5 }) {
		viol(t, "BatchDurable not called for 5 Sync commits")
		return
	}
	maxJob := 0
	for _, in := range r.all() {
		if in.JobID > maxJob {
			maxJob = in.JobID
		}
		if e, ok := recvErr(goWait(func() error { return db.WaitForJobDurability(in.JobID) }), 10*time.Second); !ok || e != nil {
			viol(t, "WaitForJobDurability(%d) for a job ID passed to BatchDurable returned (%v, returned=%v), expected nil", in.JobID, e, ok)
		}
		if e, ok := recvErr(goWait(func() error { return db.WaitForJobDurabilityContext(ctx, in.JobID) }), 10*time.Second); !ok || e != nil {
			viol(t, "WaitForJobDurabilityContext(%d) returned (%v, returned=%v), expected nil", in.JobID, e, ok)
		}
	}
	unknownCases := map[string]int{"zero": 0, "never-seen": maxJob + 1000000}
	for name, id := range unknownCases {
		for _, ctxv := range []bool{false, true} {
			var e error
			var ok bool
			if ctxv {
				e, ok = recvErr(goWait(func() error { return db.WaitForJobDurabilityContext(ctx, id) }), 10*time.Second)
			} else {
				e, ok = recvErr(goWait(func() error { return db.WaitForJobDurability(id) }), 10*time.Second)
			}
			if !ok {
				viol(t, "WaitForJobDurability(%d) (%s ID, ctx variant=%v) blocked for 10s; expected an immediate error containing \"unknown\"", id, name, ctxv)
			} else if e == nil || !strings.Contains(e.Error(), "unknown") {
				viol(t, "WaitForJobDurability(%d) (%s ID, ctx variant=%v) returned %v; expected an error whose message contains \"unknown\"", id, name, ctxv, e)
			} else if strings.Contains(e.Error(), "expired") {
				viol(t, "the \"unknown\" error for job ID %d also says \"expired\" (%q); the two errors must be distinguishable", id, e.Error())
			}
		}
	}
	// expiry: after many more commits the oldest job ID leaves the bounded retention window
	first := r.all()[0].JobID
	for i := 0; i < 70000; i++ {
		_ = db.Set([]byte("bulk"), []byte("v"), syncOpts)
	}
	if !eventually(60*time.Second, func() bool { return r.count() >= 70005 }) {
		noinfo(t, "only %d of 70005 callbacks arrived", r.count())
	}
	for _, ctxv := range []bool{false, true} {
		var e error
		if ctxv {
			e = db.WaitForJobDurabilityContext(ctx, first)
		} else {
			e = db.WaitForJobDurability(first)
		}
		if e != nil && !strings.Contains(e.Error(), "expired") {
			viol(t, "WaitForJobDurability(%d) for a job seen 70000 commits ago returned %q; it is either still retained (nil) or outside the retention window, in which case the message must contain \"expired\"", first, e.Error())
		}
		if e != nil && strings.Contains(e.Error(), "unknown") {
			viol(t, "the \"expired\" error for job ID %d also says \"unknown\" (%q); the two errors must be distinguishable", first, e.Error())
		}
	}
}

// ---------------------------------------------------------------- R9: DurableState

func TestR9(t *testing.T) {
	db := open(t, cfg{}) // no BatchDurable configured
	defer db.Close()
	if _, err := db.DurableState(); err != nil {
		viol(t, "DurableState() on a fresh DB returned error %v, expected nil", err)
	}
	prev, _ := db.DurableState()
	for i := 0; i < 6; i++ {
		b := commit(t, db, fmt.Sprintf("k%d", i), syncOpts)
		s := b.SeqNum()
		if !eventually(10*time.Second, func() bool { st, _ := db.DurableState(); return st >= s }) {
			st, _ := db.DurableState()
			viol(t, "DurableState() highest durable seqnum = %v, still below %v 10s after that Sync commit returned", st, s)
			return
		}
		st, err := db.DurableState()
		if err != nil {
			viol(t, "DurableState() returned error %v after successful Sync commits", err)
		}
		if st < prev {
			viol(t, "DurableState() highest durable seqnum went backwards: %v after %v", st, prev)
		}
		prev = st
	}
	// non-sync commits and reads of the state must not break anything
	_ = db.Set([]byte("ns"), []byte("v"), noSyncOpts)
	if _, err := db.DurableState(); err != nil {
		viol(t, "DurableState() returned error %v after a NoSync commit", err)
	}
}

// ---------------------------------------------------------------- R10: DurabilityStats and PendingWaiters

func TestR10(t *testing.T) {
	db := open(t, cfg{}) // no BatchDurable configured
	defer db.Close()
	z := db.DurabilityStats()
	zero := pebble.DurabilityStats{}
	if !reflect.DeepEqual(z, zero) {
		viol(t, "DurabilityStats() before any commit = %+v, expected all fields zero", z)
	}
	const K = 5
	var last *pebble.Batch
	for i := 0; i < K; i++ {
		last = commit(t, db, fmt.Sprintf("k%d", i), syncOpts)
	}
	ls := last.SeqNum()
	if !eventually(10*time.Second, func() bool { return db.DurabilityStats().TotalDurableCommits >= K }) {
		viol(t, "DurabilityStats().TotalDurableCommits = %d, expected %d, 10s after %d Sync commits", db.DurabilityStats().TotalDurableCommits, K, K)
		return
	}
	st := db.DurabilityStats()
	if st.TotalDurableCommits != K {
		viol(t, "DurabilityStats().TotalDurableCommits = %d after %d sequential Sync commits, expected %d", st.TotalDurableCommits, K, K)
	}
	if st.TotalFailedCommits != 0 || st.FirstErr != nil {
		viol(t, "DurabilityStats() = TotalFailedCommits %d, FirstErr %v after only successful commits, expected 0 and nil", st.TotalFailedCommits, st.FirstErr)
	}
	if st.HighestDurableSeqNum < ls {
		viol(t, "DurabilityStats().HighestDurableSeqNum = %v after Sync commit of seqnum %v", st.HighestDurableSeqNum, ls)
	}
	if st.CumulativeSyncDuration <= 0 || st.MaxSyncDuration <= 0 {
		viol(t, "DurabilityStats() CumulativeSyncDuration=%v MaxSyncDuration=%v after %d Sync commits, expected both > 0", st.CumulativeSyncDuration, st.MaxSyncDuration, K)
	}
	if st.MaxSyncDuration > st.CumulativeSyncDuration {
		viol(t, "DurabilityStats() MaxSyncDuration=%v exceeds CumulativeSyncDuration=%v", st.MaxSyncDuration, st.CumulativeSyncDuration)
	}
	if st.PendingWaiters != 0 {
		viol(t, "DurabilityStats().PendingWaiters = %d with no goroutine waiting, expected 0", st.PendingWaiters)
	}
	// PendingWaiters = goroutines currently blocked in wait APIs
	ctx, cancel := context.WithCancel(context.Background())
	far := ls + 1000
	w1 := goWait(func() error { return db.WaitForDurability(ls + 6) })
	w2 := goWait(func() error { return db.WaitForDurabilityContext(ctx, far) })
	w3 := goWait(func() error { return db.WaitForDurabilityBatch(sl(ls, ls+7)) })
	if !eventually(10*time.Second, func() bool { return db.DurabilityStats().PendingWaiters == 3 }) {
		viol(t, "DurabilityStats().PendingWaiters = %d with 3 goroutines blocked in WaitForDurability/WaitForDurabilityContext/WaitForDurabilityBatch, expected 3", db.DurabilityStats().PendingWaiters)
	}
	cancel()
	if _, ok := recvErr(w2, 10*time.Second); !ok {
		noinfo(t, "context waiter did not return after cancel")
	}
	if !eventually(10*time.Second, func() bool { return db.DurabilityStats().PendingWaiters == 2 }) {
		viol(t, "DurabilityStats().PendingWaiters = %d after one of 3 blocked waiters was cancelled, expected 2", db.DurabilityStats().PendingWaiters)
	}
	for i := 0; i < 12; i++ {
		commit(t, db, fmt.Sprintf("more-%d", i), syncOpts)
	}
	recvErr(w1, 15*time.Second)
	recvErr(w3, 15*time.Second)
	if !eventually(10*time.Second, func() bool { return db.DurabilityStats().PendingWaiters == 0 }) {
		viol(t, "DurabilityStats().PendingWaiters = %d after all waiters returned, expected 0", db.DurabilityStats().PendingWaiters)
	}
}

// ---------------------------------------------------------------- R12: DurabilityNotify

func TestR12(t *testing.T) {
	db := open(t, cfg{}) // no BatchDurable configured
	b0 := commit(t, db, "k0", syncOpts)
	s0 := b0.SeqNum()
	var ch <-chan error = db.DurabilityNotify(s0)
	if e, ok := recvErr(ch, 10*time.Second); !ok || e != nil {
		viol(t, "DurabilityNotify(%v) of an already durable seqnum delivered (%v, received=%v), expected a nil error", s0, e, ok)
	}
	// 0 is durable after any commit
	if e, ok := recvErr(db.DurabilityNotify(0), 10*time.Second); !ok || e != nil {
		viol(t, "DurabilityNotify(0) after a commit delivered (%v, received=%v), expected nil", e, ok)
	}
	// future seqnum: nothing yet, then nil once durable
	target := s0 + 5
	f1 := db.DurabilityNotify(target)
	f2 := db.DurabilityNotify(target)
	select {
	case e := <-f1:
		viol(t, "DurabilityNotify(%v) delivered %v before that sequence number was durable", target, e)
	case <-time.After(300 * time.Millisecond):
	}
	for i := 0; i < 10; i++ {
		commit(t, db, fmt.Sprintf("more-%d", i), syncOpts)
	}
	for i, c := range []<-chan error{f1, f2} {
		if e, ok := recvErr(c, 15*time.Second); !ok || e != nil {
			viol(t, "DurabilityNotify(%v) (subscriber %d) delivered (%v, received=%v) after the seqnum became durable, expected a nil error", target, i, e, ok)
		}
	}
	// bounded number of outstanding subscriptions
	far := s0 + 1000000000
	const N = 1 << 21
	subs := make([]<-chan error, 0, 1024)
	rejected := -1
	for i := 0; i < N; i++ {
		c := db.DurabilityNotify(far)
		select {
		case e := <-c:
			if e == nil {
				viol(t, "DurabilityNotify(%v) for a sequence number that cannot become durable delivered a nil error immediately", far)
				rejected = -2
			} else {
				rejected = i
			}
		default:
			if i < 1024 {
				subs = append(subs, c)
			}
		}
		if rejected != -1 {
			break
		}
	}
	if rejected == -1 {
		viol(t, "%d outstanding DurabilityNotify subscriptions were all accepted; the number of outstanding subscriptions must be bounded, with excess callers getting a channel pre-filled with a non-nil error", N)
	} else if rejected >= 0 {
		// still rejected for a further call
		c := db.DurabilityNotify(far)
		select {
		case e := <-c:
			if e == nil {
				viol(t, "after the subscription bound was reached, a further DurabilityNotify delivered a nil error")
			}
		default:
			viol(t, "after the subscription bound was reached, a further DurabilityNotify returned a channel that was not pre-filled with an error")
		}
	}
	_ = subs
	go db.Close()
}

// ---------------------------------------------------------------- R13: close unblocks all waiters

func TestR13(t *testing.T) {
	db := open(t, cfg{}) // no BatchDurable configured
	b0 := commit(t, db, "k0", syncOpts)
	far := b0.SeqNum() + 1000000
	ctx := context.Background()
	waiters := map[string]<-chan error{
		"WaitForDurability":             goWait(func() error { return db.WaitForDurability(far) }),
		"WaitForDurabilityContext":      goWait(func() error { return db.WaitForDurabilityContext(ctx, far) }),
		"WaitForDurabilityBatch":        goWait(func() error { return db.WaitForDurabilityBatch(sl(far)) }),
		"WaitForDurabilityBatchContext": goWait(func() error { return db.WaitForDurabilityBatchContext(ctx, sl(far)) }),
	}
	note := db.DurabilityNotify(far)
	if !eventually(10*time.Second, func() bool { return db.DurabilityStats().PendingWaiters >= 4 }) {
		time.Sleep(500 * time.Millisecond) // fall back: give the goroutines time to block
	}
	for name, ch := range waiters {
		select {
		case e := <-ch:
			noinfo(t, "%s returned %v before the DB was closed", name, e)
		default:
		}
	}
	closeDone := make(chan error, 1)
	go func() { closeDone <- db.Close() }()
	if _, ok := recvErr(closeDone, 60*time.Second); !ok {
		viol(t, "DB.Close() did not return within 60s while goroutines were blocked in the wait APIs")
		return
	}
	for name, ch := range waiters {
		e, ok := recvErr(ch, 10*time.Second)
		if !ok {
			viol(t, "%s is still blocked 10s after DB.Close(); all waiters must unblock with an error on DB close", name)
		} else if e == nil {
			viol(t, "%s returned nil after DB.Close() for a seqnum that never became durable, expected an error", name)
		}
	}
	if e, ok := recvErr(note, 10*time.Second); !ok {
		viol(t, "a DurabilityNotify channel received nothing within 10s of DB.Close(); expected a non-nil error")
	} else if e == nil {
		viol(t, "a DurabilityNotify channel delivered nil after DB.Close() for a seqnum that never became durable, expected a non-nil error")
	}
}

// ---------------------------------------------------------------- R14: DisableWAL

func TestR14(t *testing.T) {
	db := open(t, cfg{disableWAL: true})
	defer db.Close()
	_ = db.Set([]byte("a"), []byte("1"), noSyncOpts)
	st, _ := db.DurableState()
	far := st + 1000000
	ctx := context.Background()
	cases := map[string]func() error{
		"WaitForDurability":             func() error { return db.WaitForDurability(far) },
		"WaitForDurabilityContext":      func() error { return db.WaitForDurabilityContext(ctx, far) },
		"WaitForDurabilityBatch":        func() error { return db.WaitForDurabilityBatch(sl(far, far+1)) },
		"WaitForDurabilityBatchContext": func() error { return db.WaitForDurabilityBatchContext(ctx, sl(far)) },
	}
	for name, f := range cases {
		if e, ok := recvErr(goWait(f), 5*time.Second); !ok {
			viol(t, "%s on a DB with DisableWAL=true blocked (>5s); expected nil immediately", name)
		} else if e != nil {
			viol(t, "%s on a DB with DisableWAL=true returned %v, expected nil immediately", name, e)
		}
	}
	if e, ok := recvErr(db.DurabilityNotify(far), 5*time.Second); !ok || e != nil {
		viol(t, "DurabilityNotify on a DB with DisableWAL=true delivered (%v, received=%v), expected a nil error immediately", e, ok)
	}
}

// ---------------------------------------------------------------- R15: Metrics

func TestR15(t *testing.T) {
	r := &recorder{}
	db := open(t, cfg{rec: r, fs: vfs.Default, dir: t.TempDir()})
	m := db.Metrics()
	if m.DurableCommitCount != 0 || m.DurableCommitDuration != 0 {
		viol(t, "Metrics DurableCommitCount=%d DurableCommitDuration=%v before any commit, expected 0 and 0", m.DurableCommitCount, m.DurableCommitDuration)
	}
	const K = 6
	for i := 0; i < K; i++ {
		commit(t, db, fmt.Sprintf("k%d", i), syncOpts)
	}
	_ = db.Set([]byte("ns"), []byte("v"), noSyncOpts)
	if !eventually(10*time.Second, func() bool { return db.Metrics().DurableCommitCount >= K }) {
		viol(t, "Metrics().DurableCommitCount = %d, expected %d, 10s after %d Sync commits with BatchDurable configured", db.Metrics().DurableCommitCount, K, K)
		return
	}
	time.Sleep(100 * time.Millisecond)
	m = db.Metrics()
	if m.DurableCommitCount != K {
		viol(t, "Metrics().DurableCommitCount = %d after %d Sync commits and 1 NoSync commit, expected %d", m.DurableCommitCount, K, K)
	}
	if m.DurableCommitDuration <= 0 {
		viol(t, "Metrics().DurableCommitDuration = %v after %d Sync commits, expected > 0", m.DurableCommitDuration, K)
	}
	var total time.Duration
	for _, in := range r.all() {
		total += in.ApplyDuration + in.SyncDuration
	}
	if m.DurableCommitDuration > total*10+5*time.Millisecond {
		viol(t, "Metrics().DurableCommitDuration = %v is far above the measured per-commit durations (%v); it is the WAL sync phase time only", m.DurableCommitDuration, total)
	}
	db.Close()
	// not configured: nothing accumulated
	db2 := open(t, cfg{dir: "db2"})
	defer db2.Close()
	for i := 0; i < 3; i++ {
		commit(t, db2, fmt.Sprintf("k%d", i), syncOpts)
	}
	time.Sleep(200 * time.Millisecond)
	m2 := db2.Metrics()
	if m2.DurableCommitCount != 0 || m2.DurableCommitDuration != 0 {
		viol(t, "Metrics DurableCommitCount=%d DurableCommitDuration=%v on a DB without BatchDurable configured, expected 0 and 0 (accumulated only when BatchDurable is configured)", m2.DurableCommitCount, m2.DurableCommitDuration)
	}
}

// ---------------------------------------------------------------- R16: TeeEventListener

func TestR16(t *testing.T) {
	ra, rb := &recorder{}, &recorder{}
	a := pebble.EventListener{BatchDurable: ra.cb}
	b := pebble.EventListener{BatchDurable: rb.cb}
	tee := pebble.TeeEventListener(a, b)
	if tee.BatchDurable == nil {
		viol(t, "TeeEventListener(a, b).BatchDurable is nil")
		return
	}
	// every callback of the three constructors is set
	for name, el := range map[string]pebble.EventListener{
		"TeeEventListener(EventListener{}, EventListener{})": pebble.TeeEventListener(pebble.EventListener{}, pebble.EventListener{}),
		"EnsureDefaults": func() pebble.EventListener { e := pebble.EventListener{}; e.EnsureDefaults(nil); return e }(),
		"MakeLoggingEventListener": pebble.MakeLoggingEventListener(nil),
	} {
		v := reflect.ValueOf(el)
		for i := 0; i < v.NumField(); i++ {
			if v.Field(i).Kind() == reflect.Func && v.Field(i).IsNil() {
				viol(t, "%s leaves callback %s nil", name, v.Type().Field(i).Name)
			}
		}
	}
	o := &pebble.Options{FS: vfs.NewMem(), Logger: &quietLogger{}, EventListener: &tee}
	d, err := pebble.Open("db", o)
	if err != nil {
		noinfo(t, "open failed: %v", err)
	}
	defer d.Close()
	for i := 0; i < 3; i++ {
		commit(t, d, fmt.Sprintf("k%d", i), &pebble.WriteOptions{Sync: true, CommitCorrelationID: uint64(100 + i)})
	}
	if !eventually(10*time.Second, func() bool { return ra.count() >= 3 && rb.count() >= 3 }) {
		viol(t, "with TeeEventListener(a, b) after 3 Sync commits a.BatchDurable was called %d times and b.BatchDurable %d times, expected 3 and 3", ra.count(), rb.count())
		return
	}
	time.Sleep(60 * time.Millisecond)
	if ra.count() != 3 || rb.count() != 3 {
		viol(t, "with TeeEventListener(a, b) after 3 Sync commits a.BatchDurable was called %d times and b.BatchDurable %d times, expected 3 and 3", ra.count(), rb.count())
	}
	A, B := ra.all(), rb.all()
	for i := 0; i < 3 && i < len(A) && i < len(B); i++ {
		if A[i].JobID != B[i].JobID || A[i].SeqNum != B[i].SeqNum || A[i].CorrelationID != uint64(100+i) || B[i].CorrelationID != uint64(100+i) {
			viol(t, "TeeEventListener delivered different/incorrect infos to a and b for commit %d: a=%+v b=%+v", i, A[i], B[i])
		}
	}
	// a Tee with only one side configured still delivers
	rc := &recorder{}
	tee2 := pebble.TeeEventListener(pebble.EventListener{}, pebble.EventListener{BatchDurable: rc.cb})
	o2 := &pebble.Options{FS: vfs.NewMem(), Logger: &quietLogger{}, EventListener: &tee2}
	d2, err := pebble.Open("db", o2)
	if err != nil {
		noinfo(t, "open failed: %v", err)
	}
	defer d2.Close()
	commit(t, d2, "k", syncOpts)
	if !eventually(10*time.Second, func() bool { return rc.count() == 1 }) {
		viol(t, "TeeEventListener(EventListener{}, b) did not deliver the Sync commit to b.BatchDurable (calls: %d)", rc.count())
	}
}
