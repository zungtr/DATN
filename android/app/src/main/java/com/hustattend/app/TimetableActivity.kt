package com.hustattend.app

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.LinearLayout
import android.widget.Spinner
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import java.time.LocalDate
import java.time.YearMonth
import kotlin.concurrent.thread

/**
 * THỜI KHÓA BIỂU, gồm 2 tab:
 *   - "Thời khóa biểu": lịch tháng (ngày có lịch học có chấm đỏ), bấm 1 ngày để xem các buổi học ngày đó
 *   - "Danh sách lớp":  chọn kỳ, xem các lớp trong kỳ, bấm 1 lớp để xem các tuần học của lớp
 */
class TimetableActivity : AppCompatActivity() {

    private var terms: List<Term> = ArrayList() // các kỳ học (cho ô chọn kỳ)
    private var timetable: Timetable? = null // thời khóa biểu của kỳ đang xem
    private var shownMonth: YearMonth = YearMonth.now() // tháng đang hiện trên lịch
    private var selectedDate: LocalDate = LocalDate.now() // ngày đang chọn trên lịch

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_timetable)
        setupSystemBars(this)
        setupTopBar(this, "Thời khóa biểu")
        setupBottomBar(this, "timetable")

        selectedDate = Clock.today()
        shownMonth = YearMonth.from(selectedDate)

        // 2 tab
        findViewById<View>(R.id.tab_calendar).setOnClickListener { showTab("calendar") }
        findViewById<View>(R.id.tab_classes).setOnClickListener { showTab("classes") }
        // Màn hình trước có thể yêu cầu mở thẳng tab "Danh sách lớp"
        if (intent.getStringExtra("tab") == "classes") {
            showTab("classes")
        } else {
            showTab("calendar")
        }

        // Nút chuyển tháng trước / tháng sau
        findViewById<View>(R.id.previous_month).setOnClickListener {
            shownMonth = shownMonth.minusMonths(1)
            showCalendar()
        }
        findViewById<View>(R.id.next_month).setOnClickListener {
            shownMonth = shownMonth.plusMonths(1)
            showCalendar()
        }

        // Hàng tên thứ T2 ... CN phía trên lịch
        val header = findViewById<LinearLayout>(R.id.weekday_header)
        for (i in 1..7) {
            val label = layoutInflater.inflate(R.layout.item_day, header, false)
            label.findViewById<TextView>(R.id.day_label).text = WEEKDAY_SHORT_NAMES[i]
            label.findViewById<View>(R.id.day_number).visibility = View.GONE
            label.findViewById<View>(R.id.day_dot).visibility = View.GONE
            header.addView(label)
        }

        loadTermsAndTimetable()
    }

    // Đổi tab: hiện khối của tab được chọn, ẩn khối kia, tô đỏ chữ và gạch dưới của tab được chọn
    fun showTab(tab: String) {
        val isCalendar = tab == "calendar"
        val red = ContextCompat.getColor(this, R.color.red)
        val grey = ContextCompat.getColor(this, R.color.text_grey)

        findViewById<View>(R.id.panel_calendar).visibility = if (isCalendar) View.VISIBLE else View.GONE
        findViewById<View>(R.id.panel_classes).visibility = if (isCalendar) View.GONE else View.VISIBLE
        findViewById<View>(R.id.tab_calendar_line).visibility = if (isCalendar) View.VISIBLE else View.INVISIBLE
        findViewById<View>(R.id.tab_classes_line).visibility = if (isCalendar) View.INVISIBLE else View.VISIBLE
        findViewById<TextView>(R.id.tab_calendar_text).setTextColor(if (isCalendar) red else grey)
        findViewById<TextView>(R.id.tab_classes_text).setTextColor(if (isCalendar) grey else red)
        setupBottomBar(this, if (isCalendar) "timetable" else "classes")
    }

    // Lần đầu mở màn hình: tải danh sách kỳ và thời khóa biểu của kỳ hiện tại
    private fun loadTermsAndTimetable() {
        thread {
            try {
                val loadedTerms = Api.getTerms()
                val loadedTimetable = Api.getTimetable(null)
                runOnUiThread {
                    terms = loadedTerms
                    timetable = loadedTimetable
                    setupTermSpinner()
                    showCalendar()
                    showClasses()
                }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    // Chọn kỳ khác trong ô chọn kỳ: tải thời khóa biểu của kỳ đó
    private fun loadTimetable(termCode: String) {
        thread {
            try {
                val loadedTimetable = Api.getTimetable(termCode)
                runOnUiThread {
                    timetable = loadedTimetable
                    // Kỳ đang diễn ra thì lịch nhảy về hôm nay, kỳ khác thì nhảy về ngày đầu kỳ
                    val term = loadedTimetable.term
                    if (term != null && !term.isCurrent) {
                        selectedDate = term.startDate
                    } else {
                        selectedDate = Clock.today()
                    }
                    shownMonth = YearMonth.from(selectedDate)
                    showCalendar()
                    showClasses()
                }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    // Ô chọn kỳ học (Spinner)
    private fun setupTermSpinner() {
        val names = ArrayList<String>()
        var selectedIndex = 0
        for (i in terms.indices) {
            names.add("Kỳ: " + terms[i].code)
            if (terms[i].code == timetable?.term?.code) {
                selectedIndex = i
            }
        }

        val spinner = findViewById<Spinner>(R.id.term_spinner)
        // ArrayAdapter: "bộ chuyển" danh sách chữ thành các dòng hiện trong ô chọn
        spinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, names)
        spinner.setSelection(selectedIndex, false)
        spinner.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
                val termCode = terms[position].code
                if (termCode != timetable?.term?.code) {
                    loadTimetable(termCode)
                }
            }

            override fun onNothingSelected(parent: AdapterView<*>?) {}
        }
    }

    // ---------------- TAB 1: LỊCH THÁNG ----------------
    private fun showCalendar() {
        findViewById<TextView>(R.id.month_title).text = "Tháng " + shownMonth.monthValue + "/" + shownMonth.year

        // Gom các ngày có lịch học vào 1 tập hợp (Set) để tra cứu nhanh
        val lessonDates = HashSet<LocalDate>()
        val currentTimetable = timetable
        if (currentTimetable != null) {
            for (lesson in currentTimetable.lessons) {
                lessonDates.add(lesson.lessonDate)
            }
        }

        // Lưới 6 hàng x 7 cột, bắt đầu từ thứ Hai của tuần chứa ngày 1
        val grid = findViewById<LinearLayout>(R.id.calendar_grid)
        grid.removeAllViews()
        val firstDay = shownMonth.atDay(1)
        var day = firstDay.minusDays((firstDay.dayOfWeek.value - 1).toLong())
        for (row in 0 until 6) {
            val rowLayout = LinearLayout(this)
            rowLayout.orientation = LinearLayout.HORIZONTAL
            for (column in 0 until 7) {
                val cell = layoutInflater.inflate(R.layout.item_day, rowLayout, false)
                val isOtherMonth = YearMonth.from(day) != shownMonth
                showDayCell(cell, day, null, day == selectedDate, isOtherMonth, lessonDates.contains(day))

                val clickedDay = day // chép ra biến riêng vì biến day còn thay đổi trong vòng lặp
                cell.setOnClickListener {
                    selectedDate = clickedDay
                    shownMonth = YearMonth.from(clickedDay)
                    showCalendar()
                }
                rowLayout.addView(cell)
                day = day.plusDays(1)
            }
            grid.addView(rowLayout)
        }

        showLessonsOfSelectedDate()
    }

    // Các buổi học của ngày đang chọn
    private fun showLessonsOfSelectedDate() {
        val lessons = ArrayList<Lesson>()
        val currentTimetable = timetable
        if (currentTimetable != null) {
            for (lesson in currentTimetable.lessons) {
                if (lesson.lessonDate == selectedDate) {
                    lessons.add(lesson)
                }
            }
        }

        val title = findViewById<TextView>(R.id.day_title)
        if (lessons.isEmpty()) {
            title.text = "Không có lịch học ngày " + formatDate(selectedDate)
        } else {
            title.text = "Bạn có " + lessons.size + " lịch học ngày " + formatDate(selectedDate)
        }

        val container = findViewById<LinearLayout>(R.id.day_lessons)
        container.removeAllViews()
        for (lesson in lessons) {
            addLessonCard(this, container, lesson)
        }
    }

    // ---------------- TAB 2: DANH SÁCH LỚP ----------------
    private fun showClasses() {
        val currentTimetable = timetable ?: return // chưa tải xong thì thôi
        val term = currentTimetable.term

        findViewById<TextView>(R.id.class_count).text = "Bạn có " + currentTimetable.classes.size + " lớp trong học kỳ:"

        val container = findViewById<LinearLayout>(R.id.class_list)
        container.removeAllViews()
        for (classInfo in currentTimetable.classes) {
            val card = layoutInflater.inflate(R.layout.item_class, container, false)
            card.findViewById<TextView>(R.id.class_title).text = classInfo.classCode + " - " + classInfo.courseName
            card.findViewById<TextView>(R.id.class_course_code).text = "Mã học phần: " + classInfo.courseCode
            card.findViewById<TextView>(R.id.class_time).text =
                lessonTimeText(classInfo.weekday, classInfo.startTime, classInfo.endTime) + ", " + classInfo.roomCode
            if (term != null) {
                card.findViewById<TextView>(R.id.class_weeks).text = "Tuần học: 1-" + term.totalWeeks
            }
            card.findViewById<TextView>(R.id.class_instructor).text = "Giảng viên: " + classInfo.instructorName

            card.setOnClickListener {
                val intent = Intent(this, ClassDetailActivity::class.java)
                intent.putExtra("class_code", classInfo.classCode)
                intent.putExtra("term_code", term?.code)
                startActivity(intent)
            }
            container.addView(card)
        }
    }
}
